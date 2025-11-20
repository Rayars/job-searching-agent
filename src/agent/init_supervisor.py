import os
import base64
import asyncio
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage, AIMessage
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from langchain_xai import ChatXAI
import sys
from pathlib import Path
from langchain_core.tools import tool
import fitz

# Ensure the repository `src/` folder is on sys.path so sibling packages (e.g. `prompts`)
# can be imported when this module is executed directly.
_src_dir = Path(__file__).resolve().parents[1]
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

from prompts.job_search_prompt import get_system_message
from prompts.supervisor_prompt import get_supervisor_system_prompt

# Dynamic recursion limit configuration (override default 6)
_SUPERVISOR_RECURSION_LIMIT = int(os.getenv("SUPERVISOR_RECURSION_LIMIT", "15"))
_SUPERVISOR_MAX_RECURSION_LIMIT = int(os.getenv("SUPERVISOR_MAX_RECURSION_LIMIT", "30"))

# Import subagent graphs
from agent.jobsdb_agent import jobsdb_subgraph
from agent.cv_analysis import CV_analysis_subgraph
from agent.word_MCP import word_subgraph

# ============================================================================
# PDF 處理工具
# ============================================================================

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


@tool
def load_pdf(base64_data: str) -> str:
    """載入 PDF 文件從 base64 編碼字串並返回其文字內容。"""
    return _load_pdf_internal(base64_data)
# ============================================================================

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
            return _load_pdf_internal(file_data)
        except Exception as e:
            return f"Error processing PDF: {str(e)}"
    
    return None


def extract_message_content(messages: list) -> str:
    """從 LangChain 消息或 Agent Chat UI 格式中提取文本和檔案內容。"""
    content_parts = []
    
    for msg in messages:
        if isinstance(msg, HumanMessage):
            msg_content = msg.content
        else:
            msg_content = msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
        
        if isinstance(msg_content, str):
            content_parts.append(msg_content)
        elif isinstance(msg_content, list):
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


# ============================================================================
# Subagent Tool Definitions (Tool Calling Pattern)
# ============================================================================

@tool
async def call_jobsdb_agent(query: str) -> str:
    """搜尋 JobsDB 上的工作機會。用於用戶想要找工作、搜尋特定職位、瀏覽招聘資訊時調用。接收搜尋查詢和工作條件。"""
    try:
        # Invoke the subagent with the user's query
        result = await jobsdb_subgraph.ainvoke({
            "messages": [HumanMessage(content=query)]
        })
        
        # Extract the final response from the subagent
        final_message = result["messages"][-1]
        response_content = final_message.content if hasattr(final_message, 'content') else str(final_message)
        
        return response_content
    except Exception as e:
        return f"JobsDB Agent Error: {str(e)}"


@tool
async def call_cv_analysis_agent(query: str) -> str:
    """分析和改進簡歷。用於用戶上傳簡歷 PDF、要求改進簡歷、生成求職文件時調用。接收簡歷內容和改進要求。"""
    try:
        # Invoke the subagent with the user's query
        result = await CV_analysis_subgraph.ainvoke({
            "messages": [HumanMessage(content=query)]
        })
        
        # Extract the final response from the subagent
        final_message = result["messages"][-1]
        response_content = final_message.content if hasattr(final_message, 'content') else str(final_message)
        
        return response_content
    except Exception as e:
        return f"CV Analysis Agent Error: {str(e)}"


@tool
async def call_word_mcp_agent(query: str) -> str:
    """操作 Word 文檔和其他文書任務。用於用戶要求建立或編輯文檔、保存為特定格式時調用。接收文檔操作指令。"""
    try:
        # Retry wrapper including recursion limit escalation
        attempt = 0
        last_error = None
        recursion_limit = _SUPERVISOR_RECURSION_LIMIT
        while attempt < 4:  # allow an extra attempt for recursion escalation
            try:
                result = await word_subgraph.ainvoke(
                    {"messages": [HumanMessage(content=query)]},
                    config={"recursion_limit": recursion_limit}
                )
                break
            except Exception as e:
                err_text = str(e)
                last_error = e
                # Recursion limit escalation
                if "Recursion limit" in err_text and recursion_limit < _SUPERVISOR_MAX_RECURSION_LIMIT:
                    recursion_limit = min(recursion_limit * 2, _SUPERVISOR_MAX_RECURSION_LIMIT)
                    attempt += 1
                    continue
                # Detect connection reset / transport errors
                if ("ConnectionResetError" in err_text or "ConnectError" in err_text or "unhandled errors in a TaskGroup" in err_text) and attempt < 3:
                    attempt += 1
                    await asyncio.sleep(0.5 * (attempt))  # incremental backoff
                    continue
                raise
        else:
            # exhausted retries / escalation
            if last_error and "Recursion limit" in str(last_error):
                return (
                    f"Word MCP Agent Error: 達到遞迴上限 {recursion_limit} 仍未完成。"
                    f" 可調整環境變量 SUPERVISOR_MAX_RECURSION_LIMIT (目前 {_SUPERVISOR_MAX_RECURSION_LIMIT}) 或檢查 word_subgraph 終止條件。"
                )
            return f"Word MCP Agent Error: 連線多次失敗 ({type(last_error).__name__}: {last_error}). 已降級，請稍後再試或重新啟動 Word MCP 服務。"
        # Extract the final response from the subagent
        
        final_message = result["messages"][-1]
        response_content = final_message.content if hasattr(final_message, 'content') else str(final_message)
        
        return response_content
    except Exception as e:
        return f"Word MCP Agent Error: {str(e)}"


# ============================================================================
# Supervisor Model Setup
# ============================================================================

# Define supervisor state
class SupervisorState(TypedDict):
    """State for the supervisor agent"""
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int


# Initialize xAI Grok model for supervisor
supervisor_model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",
    temperature=0.7,  # Lower temperature for routing decisions
    search_parameters={
        "mode": "auto",
        "max_search_results": 20
    },
)

# Bind subagent tools to the supervisor model
supervisor_tools = [call_jobsdb_agent, call_cv_analysis_agent, call_word_mcp_agent]
supervisor_model_with_tools = supervisor_model.bind_tools(supervisor_tools)


# ============================================================================
# Supervisor Graph Nodes
# ============================================================================

def supervisor_llm_call(state: SupervisorState):
    """
    Supervisor LLM node - determines which subagent to call.
    Implements routing based on user request content.
    """
    extracted_content = extract_message_content(state["messages"])
    
    # Get supervisor system prompt
    system_message = SystemMessage(content=get_supervisor_system_prompt())
    
    # Build messages to send to supervisor model
    if state["messages"] and extracted_content:
        last_msg_content = state["messages"][-1].content if hasattr(state["messages"][-1], 'content') else ""
        if extracted_content != last_msg_content:
            processed_message = HumanMessage(content=extracted_content)
            messages_to_send = [system_message, processed_message]
        else:
            messages_to_send = [system_message] + state["messages"]
    else:
        messages_to_send = [system_message] + state["messages"]
    
    # Invoke supervisor model
    response = supervisor_model_with_tools.invoke(messages_to_send)
    
    return {
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1
    }


async def supervisor_tool_node(state: SupervisorState):
    """
    Tool execution node - invokes the selected subagent asynchronously.
    """
    result = []
    last_message = state["messages"][-1]
    
    if not hasattr(last_message, 'tool_calls') or not last_message.tool_calls:
        return {"messages": []}
    
    tools_by_name = {tool.name: tool for tool in supervisor_tools}
    
    for tool_call in last_message.tool_calls:
        if tool_call["name"] in tools_by_name:
            tool = tools_by_name[tool_call["name"]]
            try:
                # Use ainvoke for async tool execution
                # Pass a recursion_limit for subgraph tools to enforce termination safety
                # Use dynamic recursion limit for subgraphs (primarily word agent)
                observation = await tool.ainvoke(tool_call["args"], config={"recursion_limit": _SUPERVISOR_RECURSION_LIMIT})
                
                # Tool now returns a string, wrap it as AIMessage
                result.append(AIMessage(content=str(observation)))
            except Exception as e:
                import traceback
                error_trace = traceback.format_exc()
                result.append(AIMessage(
                    content=f"Tool execution error: {str(e)}\n\nDetails:\n{error_trace}"
                ))
    
    return {"messages": result}


def should_continue(state: SupervisorState) -> str:
    """
    Conditional routing - determines if tool should be executed or workflow ends.
    """
    last_message = state["messages"][-1]
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    return END


def should_continue_after_tool(state: SupervisorState) -> str:
    """
    Conditional routing after tool execution - ends workflow instead of looping.
    The subagent has processed the request; return result to user.
    """
    # After tool execution, we have the result from subagent
    # Return to END to complete the workflow, not loop back to llm_call
    return END


# ============================================================================
# Build Supervisor Graph
# ============================================================================

supervisor_graph = StateGraph(SupervisorState)

# Add nodes
supervisor_graph.add_node("llm_call", supervisor_llm_call)
supervisor_graph.add_node("tool_node", supervisor_tool_node)

# Add edges
supervisor_graph.add_edge(START, "llm_call")
supervisor_graph.add_conditional_edges(
    "llm_call",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
supervisor_graph.add_conditional_edges(
    "tool_node",
    should_continue_after_tool,
    {END: END}
)

# Compile supervisor graph
app = supervisor_graph.compile()
