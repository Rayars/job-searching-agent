import os
import re
from datetime import datetime
import pdfkit
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage, AIMessage
import operator
from langgraph.graph import StateGraph, START, END
from langchain_xai import ChatXAI
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from config.env
load_dotenv()

# Configure pdfkit with wkhtmltopdf
# 自动检测系统，使用合适的默认路径
import platform
if platform.system() == "Windows":
    default_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
else:  # Linux/Mac
    default_wkhtmltopdf = "/usr/bin/wkhtmltopdf"

wkhtmltopdf_path = os.getenv("WKHTMLTOPDF_PATH", default_wkhtmltopdf)

try:
    # 检查文件是否存在
    if os.path.exists(wkhtmltopdf_path):
        pdfkit_config = pdfkit.configuration(wkhtmltopdf=wkhtmltopdf_path)
        print(f"[Init] pdfkit configured with: {wkhtmltopdf_path}")
    else:
        print(f"[Init] wkhtmltopdf not found at {wkhtmltopdf_path}, pdfkit disabled")
        pdfkit_config = None
except Exception as e:
    print(f"[Init] Failed to configure pdfkit: {e}")
    pdfkit_config = None
# Ensure the repository `src/` folder is on sys.path so sibling packages (e.g. `prompts`)
# can be imported when this module is executed directly.
_src_dir = Path(__file__).resolve().parents[1]
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))
from prompts.cv_analysis_prompt import get_system_message
from langchain_core.tools import tool
from tools.pdf_tools import load_pdf, _load_pdf_internal
# from utils.pdf_to_docx import pdf_to_docx  # DOCX conversion disabled

# PDF loading centralized in tools/pdf_tools.py

# 提取 HTML 代碼並保存到文件，同時轉換為 PDF
def _extract_and_save_html_internal(response_text: str) -> tuple:
    """
    從回應中提取 HTML 代碼，保存到 document_output/yyyyMMddhhmmss.html，
    轉換為 PDF 保存到 document_output/yyyyMMddhhmmss.pdf。
    （DOCX 轉換目前已停用）
    返回 (html_content, file_path, download_link, pdf_path, pdf_download_link, docx_path, docx_download_link, text_without_html)
    或 (None, None, None, None, None, None, None, original_text) 如果沒有找到 HTML。
    """
    if not response_text:
        return None, None, None, None, None, None, None, response_text
    
    # 使用正則表達式提取 HTML 代碼（匹配 <html...> 到 </html>）
    html_pattern = r'<html[^>]*>.*?</html>'
    match = re.search(html_pattern, response_text, re.IGNORECASE | re.DOTALL)
    
    if not match:
        # 嘗試更寬鬆的模式，匹配任何 <...> 標籤
        html_pattern = r'<!DOCTYPE[^>]*>.*?</html>|<html[^>]*>.*?</html>'
        match = re.search(html_pattern, response_text, re.IGNORECASE | re.DOTALL)
    
    if not match:
        return None, None, None, None, None, None, None, response_text
    
    html_content = match.group(0)
    
    # 移除 HTML 代碼，保留其他文本內容
    text_without_html = response_text[:match.start()] + response_text[match.end():]
    text_without_html = text_without_html.strip()
    
    # 建立 document_output 目錄如果不存在
    output_dir = Path(_src_dir).parent / "document_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 使用時間戳記創建檔名 (yyyyMMddhhmmss)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    html_file_name = f"{timestamp}.html"
    pdf_file_name = f"{timestamp}.pdf"
    docx_file_name = f"{timestamp}.docx"
    
    html_file_path = output_dir / html_file_name
    pdf_file_path = output_dir / pdf_file_name
    docx_file_path = output_dir / docx_file_name
    
    # 保存 HTML 到文件
    try:
        with open(html_file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # 嘗試轉換 HTML 為 PDF
        pdf_download_link = None
        docx_download_link = None
        try:
            # pdfkit.from_file() 的正確用法：添加 options 加快轉換
            print(f"[DEBUG] Starting PDF conversion...")
            print(f"[DEBUG] HTML file: {html_file_path}")
            print(f"[DEBUG] PDF file: {pdf_file_path}")
            
            options = {
                'page-size': 'A4',
                'margin-top': '0.75in',
                'margin-right': '0.75in',
                'margin-bottom': '0.75in',
                'margin-left': '0.75in',
                'encoding': "UTF-8",
                'enable-local-file-access': None
            }
            
            result = pdfkit.from_file(str(html_file_path), str(pdf_file_path), configuration=pdfkit_config, options=options)
            
            print(f"[DEBUG] pdfkit.from_file returned: {result}")
            print(f"[DEBUG] PDF file exists after conversion: {pdf_file_path.exists()}")
            
            if pdf_file_path.exists():
                pdf_download_link = f"document_output/{pdf_file_name}"
                print(f"[PDF Success] Created: {pdf_file_path} ({pdf_file_path.stat().st_size} bytes)")
                
                # DOCX 轉換已停用：以下區塊被註解保留以供未來恢復
                # try:
                #     print(f"[DEBUG] Starting DOCX conversion from PDF...")
                #     with open(pdf_file_path, 'rb') as pdf_file:
                #         pdf_bytes = pdf_file.read()
                #     docx_bytes = pdf_to_docx(pdf_bytes)
                #     with open(docx_file_path, 'wb') as docx_file:
                #         docx_file.write(docx_bytes)
                #     docx_download_link = f"document_output/{docx_file_name}"
                #     print(f"[DOCX Success] Created: {docx_file_path} ({docx_file_path.stat().st_size} bytes)")
                # except Exception as docx_error:
                #     print(f"[DOCX Error] Exception type: {type(docx_error).__name__}")
                #     print(f"[DOCX Error] Message: {str(docx_error)}")
                #     import traceback
                #     traceback.print_exc()
            else:
                print(f"[PDF Warning] File not created despite no error")
        except Exception as pdf_error:
            # 如果 PDF 轉換失敗，只返回 HTML 鏈接
            print(f"[PDF Error] Exception type: {type(pdf_error).__name__}")
            print(f"[PDF Error] Message: {str(pdf_error)}")
            import traceback
            traceback.print_exc()
            pass
        
        # 返回相對路徑作為下載鏈接
        html_download_link = f"document_output/{html_file_name}"
        return html_content, str(html_file_path), html_download_link, str(pdf_file_path) if pdf_download_link else None, pdf_download_link, str(docx_file_path) if docx_download_link else None, docx_download_link, text_without_html
    except Exception as e:
        print(f"[HTML Save Error] {type(e).__name__}: {str(e)}")
        return None, None, None, None, None, None, None, response_text

@tool
def extract_and_save_html(response_text: str) -> str:
    """
    從 XAI 回應中提取 HTML 代碼，保存到 document_output/yyyyMMddhhmmss.html，
    轉換為 PDF 並返回下載鏈接。（DOCX 轉換已停用）如果沒有找到 HTML，則返回空字符串。
    """
    html_content, html_file_path, html_download_link, pdf_file_path, pdf_download_link, docx_file_path, docx_download_link, text_without_html = _extract_and_save_html_internal(response_text)
    if html_download_link:
        links = [f"HTML: {html_download_link}"]
        if pdf_download_link:
            links.append(f"PDF: {pdf_download_link}")
        if docx_download_link:
            links.append(f"DOCX: {docx_download_link}")
        return "\n".join(links)
    return ""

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

tools = [load_pdf, extract_and_save_html]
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
        "max_search_results": 20
    },
)
model_with_tools = model.bind_tools(tools)

# 定義狀態
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int

# 節點：LLM 調用
def llm_call_cv_analysis(state: MessagesState):
    # 调试：打印收到的消息数量和类型
    messages = state["messages"]
    print(f"\n[CV Analysis] 收到 {len(messages)} 条消息:")
    for i, msg in enumerate(messages[-5:], start=max(0, len(messages)-5)):
        msg_type = type(msg).__name__
        content_preview = str(msg.content)[:100] if hasattr(msg, 'content') else "No content"
        print(f"  [{i}] {msg_type}: {content_preview}...")
    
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
    
    # 呼叫模型並取得原始回應
    raw_response = model_with_tools.invoke(messages_to_send)

    # 擷取純文字內容
    raw_text = getattr(raw_response, "content", str(raw_response))
    
    # 檢查是否包含 HTML 代碼，如果有則提取、保存、轉換 PDF 和 DOCX 並移除 HTML
    html_content, html_file_path, html_download_link, pdf_file_path, pdf_download_link, docx_file_path, docx_download_link, text_without_html = _extract_and_save_html_internal(raw_text)
    
    # 使用移除 HTML 後的文本，並在末尾加入下載鏈接
    if html_download_link:
        # 用提示文字替換 HTML 代碼位置
        edited_text = text_without_html + "\n\nPlease check the HTML download for more details"
        
        # 在末尾加入 HTML 下載鏈接
        html_url = f"http://localhost:8000/download/{html_download_link.split('/')[-1]}"
        edited_text = edited_text + f"\n\n[📥 HTML Document Download]\n{html_url}"
        
        # 如果 PDF 轉換成功，加入 PDF 下載鏈接
        if pdf_download_link:
            pdf_url = f"http://localhost:8000/download/{pdf_download_link.split('/')[-1]}"
            edited_text = edited_text + f"\n\n[📄 PDF Document Download]\n{pdf_url}"
        
        # DOCX 下載鏈接目前已停用
        # if docx_download_link:
        #     docx_url = f"http://localhost:8000/download/{docx_download_link.split('/')[-1]}"
        #     edited_text = edited_text + f"\n\n[📋 DOCX Document Download]\n{docx_url}"
    else:
        edited_text = text_without_html
    
    processed_message = AIMessage(content=edited_text)

    return {
        "messages": [processed_message],
        "llm_calls": state.get("llm_calls", 0) + 1
    }

# 節點：工具執行
def cv_analysis_tool_node(state: MessagesState):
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
graph.add_node("llm_call", llm_call_cv_analysis)
graph.add_node("tool_node", cv_analysis_tool_node)
graph.add_edge(START, "llm_call")
graph.add_conditional_edges("llm_call", should_continue, {"tool_node": "tool_node", END: END})
graph.add_edge("tool_node", "llm_call")

# Compile (checkpointer handled by LangGraph API in deployment)
app = graph.compile()
CV_analysis_subgraph = app  # Alias for langgraph.json