import os
import base64
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage
import operator
from langgraph.graph import StateGraph, START, END
from langchain_xai import ChatXAI
import sys
from pathlib import Path
# Ensure the repository `src/` folder is on sys.path so sibling packages (e.g. `prompts`)
# can be imported when this module is executed directly.
_src_dir = Path(__file__).resolve().parents[1]
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))
from prompts.job_search_prompt import get_system_message
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver  # 內存 checkpointer
import fitz  # PyMuPDF for in-memory PDF handling

# 定義 PDF 載入函數（未裝飾的版本用於內部使用）
def _load_pdf_internal(base64_data: str) -> str:
    """載入 PDF 文件從 base64 編碼字串並返回其文字內容。"""
    try:
        pdf_bytes = base64.b64decode(base64_data)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text() + "\n\n"
        doc.close()
        return text
    except Exception as e:
        raise ValueError(f"Error processing PDF: {str(e)}")

# 定義工具
@tool
def load_pdf(base64_data: str) -> str:
    """載入 PDF 文件從 base64 編碼字串並返回其文字內容。"""
    return _load_pdf_internal(base64_data)

def process_file_content(content_item: dict) -> str:
    """從 Agent Chat UI 的檔案內容項目中提取和處理檔案。
    
    期望的格式:
    {
        "type": "file",
        "mimeType": "application/pdf",
        "data": "<base64_encoded_data>"
    }
    """
    if content_item.get("type") != "file":
        return None
    
    mime_type = content_item.get("mimeType", "")
    file_data = content_item.get("data", "")
    
    if mime_type == "application/pdf" and file_data:
        try:
            # 使用內部函數來處理 base64 PDF 數據
            return _load_pdf_internal(file_data)
        except Exception as e:
            return f"Error processing PDF: {str(e)}"
    
    return None

def extract_message_content(messages: list) -> str:
    """從 LangChain 消息或 Agent Chat UI 格式中提取文本和檔案內容。"""
    content_parts = []
    
    for msg in messages:
        # 如果是 HumanMessage，提取其內容
        if isinstance(msg, HumanMessage):
            msg_content = msg.content
        else:
            # 嘗試從消息字典中獲取內容
            msg_content = msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
        
        if isinstance(msg_content, str):
            content_parts.append(msg_content)
        elif isinstance(msg_content, list):
            # 處理 Agent Chat UI 格式的內容陣列
            for content_item in msg_content:
                if isinstance(content_item, dict):
                    if content_item.get("type") == "text":
                        text = content_item.get("text", "")
                        if text:
                            content_parts.append(text)
                    elif content_item.get("type") == "file":
                        file_content = process_file_content(content_item)
                        if file_content:
                            content_parts.append(f"[PDF Content]\n{file_content}")
    
    return "\n".join(content_parts)

tools = [load_pdf]
tools_by_name = {tool.name: tool for tool in tools}

# 初始化 xAI Grok 模型
model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",  # 或最新模型如 "grok-4-fast-reasoning"
    temperature=1,
    # Restrict live web search to Hong Kong only (ISO alpha-2: "HK").
    # This uses the Live Search `sources` parameter to limit web results
    # to the country specified. If your SDK requires SearchParameters
    # objects or helper constructors (e.g. `web_source(country=...)`),
    # you can instead construct that and pass it here.
    search_parameters={
        "mode": "auto",
        "max_search_results": 20,
        "sources": [
            {
                "type": "web",
                "country": "HK",
                # Exclude these Hong Kong job portals from live web search
                "excluded_websites": [
                    "www.ctgoodjobs.hk",
                    "hk.indeed.com",
                    "hk.jobsdb.com"
                ]
            }
        ]
    },
)
model_with_tools = model.bind_tools(tools)

# 定義狀態
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int

# 節點：LLM 調用
def llm_call(state: MessagesState):
    # 提取消息內容（包括檔案內容）
    extracted_content = extract_message_content(state["messages"])
    
    # 構建系統消息 (specialized for HK job search)
    system_message = get_system_message()
    
    # 如果有提取的內容（特別是 PDF 內容），建立一個新的消息
    if state["messages"] and extracted_content:
        last_msg_content = state["messages"][-1].content if hasattr(state["messages"][-1], 'content') else ""
        if extracted_content != last_msg_content:
            processed_message = HumanMessage(content=extracted_content)
            messages_to_send = [system_message, processed_message]
        else:
            messages_to_send = [system_message] + state["messages"]
    else:
        messages_to_send = [system_message] + state["messages"]
    
    return {
        "messages": [
            model_with_tools.invoke(messages_to_send)
        ],
        "llm_calls": state.get("llm_calls", 0) + 1
    }

# 節點：工具執行
def tool_node(state: MessagesState):
    result = []
    last_message = state["messages"][-1]
    if not hasattr(last_message, 'tool_calls') or not last_message.tool_calls:
        return {"messages": []}
    for tool_call in last_message.tool_calls:
        tool = tools_by_name[tool_call["name"]]
        observation = tool.invoke(tool_call["args"])
        result.append(ToolMessage(
            content=str(observation),
            tool_call_id=tool_call["id"]
        ))
    return {"messages": result}

# 條件路由
def should_continue(state: MessagesState) -> str:
    last_message = state["messages"][-1]
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    return END

# 構建圖
graph = StateGraph(MessagesState)
graph.add_node("llm_call", llm_call)
graph.add_node("tool_node", tool_node)
graph.add_edge(START, "llm_call")
graph.add_conditional_edges("llm_call", should_continue, {"tool_node": "tool_node", END: END})
graph.add_edge("tool_node", "llm_call")

# 編譯（添加 checkpointer 支援持久狀態）
checkpointer = MemorySaver()  # 內存；生產用 SqliteSaver.from_conn_string("checkpoints.db")
app = graph.compile(checkpointer=checkpointer)