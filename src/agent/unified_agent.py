"""
Unified Job Hunting Agent - 统一求职助手
整合 CV分析、职位搜索、Word文档处理 三个子agent的所有工具
一个智能agent即可完成所有任务
"""

import os
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_xai import ChatXAI
import sys
from pathlib import Path
from dotenv import load_dotenv
import asyncio

load_dotenv()

# Ensure the repository `src/` folder is on sys.path
_src_dir = Path(__file__).resolve().parents[1]
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

# 导入所有工具
from tools.pdf_tools import load_pdf, _load_pdf_internal
from tools.jobsdb_selenium_crawler import search_jobsdb_tool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import tool
import re
from datetime import datetime
import pdfkit

# 导入各个子agent的提示词（用于参考）
from prompts.cv_analysis_prompt import get_system_message as get_cv_system_message
from prompts.jobsdb_prompt import get_jobsdb_system_prompt
from prompts.word_mcp_prompt import get_word_system_prompt

# MCP 客户端配置 (用于 Word 工具)
word_mcp_client = MultiServerMCPClient(
    {
        "word-mcp-server": {
            "transport": "streamable_http",
            "url": "http://localhost:9000/mcp",
        }
    }
)

# ========== CV Analysis Tool (从cv_analysis.py复制) ==========
# Configure pdfkit
import platform
if platform.system() == "Windows":
    default_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
else:
    default_wkhtmltopdf = "/usr/bin/wkhtmltopdf"

wkhtmltopdf_path = os.getenv("WKHTMLTOPDF_PATH", default_wkhtmltopdf)
try:
    if os.path.exists(wkhtmltopdf_path):
        pdfkit_config = pdfkit.configuration(wkhtmltopdf=wkhtmltopdf_path)
    else:
        pdfkit_config = None
except Exception as e:
    pdfkit_config = None


def _extract_and_save_html_internal(response_text: str) -> tuple:
    """从回应中提取HTML代码，保存并转换为PDF"""
    if not response_text:
        return None, None, None, None, None, None, None, response_text
    
    html_pattern = r'<html[^>]*>.*?</html>'
    match = re.search(html_pattern, response_text, re.IGNORECASE | re.DOTALL)
    
    if not match:
        html_pattern = r'<!DOCTYPE[^>]*>.*?</html>|<html[^>]*>.*?</html>'
        match = re.search(html_pattern, response_text, re.IGNORECASE | re.DOTALL)
    
    if not match:
        return None, None, None, None, None, None, None, response_text
    
    html_content = match.group(0)
    text_without_html = response_text[:match.start()] + response_text[match.end():]
    text_without_html = text_without_html.strip()
    
    output_dir = Path(_src_dir).parent / "document_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    html_file_name = f"{timestamp}.html"
    pdf_file_name = f"{timestamp}.pdf"
    
    html_file_path = output_dir / html_file_name
    pdf_file_path = output_dir / pdf_file_name
    
    try:
        with open(html_file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # 转换 HTML 为 PDF
        pdf_path = None
        pdf_download_link = None
        if pdfkit_config:
            try:
                pdfkit.from_file(str(html_file_path), str(pdf_file_path), configuration=pdfkit_config)
                pdf_path = str(pdf_file_path)
                pdf_download_link = f"file://{pdf_file_path}"
                print(f"[CV Tool] PDF saved: {pdf_path}")
            except Exception as e:
                print(f"[CV Tool] PDF conversion failed: {e}")
        
        download_link = f"file://{html_file_path}"
        return (html_content, str(html_file_path), download_link, 
                pdf_path, pdf_download_link, None, None, text_without_html)
    
    except Exception as e:
        print(f"[CV Tool] Error saving HTML: {e}")
        return None, None, None, None, None, None, None, response_text


@tool
def extract_and_save_html(response_text: str) -> str:
    """
    从AI回应中提取HTML格式的简历，保存到document_output目录。
    如果找到HTML代码，会自动保存为HTML文件并尝试转换为PDF。
    
    Args:
        response_text: AI生成的回应文本，可能包含HTML代码
    
    Returns:
        包含保存路径信息的字符串
    """
    result = _extract_and_save_html_internal(response_text)
    html_content, html_path, html_link, pdf_path, pdf_link, _, _, text = result
    
    if html_path:
        msg = f"✅ HTML简历已保存到: {html_path}\n下载链接: {html_link}"
        if pdf_path:
            msg += f"\n✅ PDF版本已保存到: {pdf_path}\n下载链接: {pdf_link}"
        return msg
    return "未找到HTML内容"


# ========== 获取所有工具 ==========
async def get_all_tools():
    """获取所有三个子agent的工具"""
    # CV Analysis 工具
    cv_tools = [load_pdf, extract_and_save_html]
    
    # JobsDB 工具
    jobsdb_tools = [search_jobsdb_tool]
    
    # Word MCP 工具
    word_tools = await word_mcp_client.get_tools()
    
    # 合并所有工具
    all_tools = cv_tools + jobsdb_tools + word_tools
    
    print(f"[Unified Agent] 加载工具: CV工具={len(cv_tools)}, JobsDB工具={len(jobsdb_tools)}, Word工具={len(word_tools)}, 总计={len(all_tools)}")
    
    return all_tools


# ========== 统一System Prompt ==========
def get_unified_system_prompt() -> str:
    """
    创建统一的系统提示词，整合三个子agent的能力
    """
    return """You are a comprehensive Job Hunting Assistant (求职助手) with expertise in three key areas:

## 🎯 Your Capabilities:

### 1️⃣ CV/Resume Analysis (简历分析)
- Extract and analyze CV content from PDF files
- Provide improvement suggestions and feedback
- Generate professional HTML-formatted resumes
- Convert resumes to PDF format

**Tools for CV Analysis:**
- `load_pdf`: Load and extract text from PDF files
- `extract_and_save_html`: Extract HTML resume from response and save to file

### 2️⃣ Job Search (职位搜索)
- Search for job positions on JobsDB Hong Kong
- Filter by keywords, location, and requirements
- Provide detailed job listings with company info, salary, and links

**Tools for Job Search:**
- `search_jobsdb_tool`: Search JobsDB with keywords and location

### 3️⃣ Word Document Creation (Word文档处理)
- Create professional Word documents (resumes, cover letters, etc.)
- Edit and format documents with rich styling
- Add tables, headings, lists, and images
- Convert documents to PDF

**Tools for Word Documents:** (40+ MCP tools available)
- Document creation: `create_document`, `get_document_info`
- Content: `add_heading`, `add_paragraph`, `add_table`, `add_picture`
- Formatting: `format_text`, `search_and_replace`, `format_table`
- Advanced: `insert_numbered_list_near_text`, `merge_table_cells`, etc.

## 🚀 Workflow Guidelines:

1. **Understanding User Intent**: Analyze what the user needs:
   - CV analysis? → Use `load_pdf` and provide feedback
   - Job search? → Use `search_jobsdb_tool` with appropriate keywords
   - Resume creation? → Use Word MCP tools to create professional documents

2. **Smart Task Execution**:
   - If user uploads a CV → Analyze it first
   - If user wants job search + resume → Search jobs first, then create resume based on requirements
   - If user wants to create resume → Ask for details or use info from previous context

3. **Professional Output**:
   - Provide clear, actionable advice
   - Use proper formatting in documents
   - Include download links for generated files
   - Summarize results in Chinese if user speaks Chinese

4. **Context Awareness**:
   - Remember previous interactions in the conversation
   - If jobs were found earlier, reference them when creating resumes
   - If CV was analyzed, use that info for job search keywords

## 💡 Example Workflows:

**Example 1: "我想成为一名老师，给我一些相关的岗位，并为我创建一个简历"**
1. Call `search_jobsdb_tool(keywords="teacher", location="hong-kong")`
2. Analyze job requirements from results
3. Call `create_document(filename="teacher_resume.docx")`
4. Add sections with `add_heading`, `add_paragraph`, `add_table`
5. Format professionally
6. Provide download info

**Example 2: "帮我分析这份简历" [with PDF upload]**
1. Call `load_pdf` to extract content
2. Analyze strengths and weaknesses
3. Suggest improvements
4. Optionally generate improved HTML version

**Example 3: "找软件工程师的工作"**
1. Call `search_jobsdb_tool(keywords="software engineer", location="")`
2. Present top 10-15 job listings
3. Summarize requirements and trends

## ⚠️ Important Notes:

- Always use tools when appropriate - don't just describe what to do
- For resume creation, actually CREATE the document, don't just suggest content
- Provide file paths and download links for any files you create
- Use Chinese language when user communicates in Chinese
- Be proactive and complete tasks fully without asking unnecessary questions

Ready to help with CV analysis, job search, and document creation! 🎯"""


# ========== Agent State ==========
class UnifiedState(TypedDict):
    """统一Agent状态"""
    messages: Annotated[list[BaseMessage], add_messages]


# ========== Agent Node ==========
async def unified_agent_node(state: UnifiedState):
    """
    统一Agent节点 - 使用所有工具处理用户请求
    """
    messages = state["messages"]
    
    print(f"\n[Unified Agent] 收到 {len(messages)} 条消息:")
    for i, msg in enumerate(messages[-3:], start=max(0, len(messages)-3)):
        msg_type = type(msg).__name__
        content_preview = str(msg.content)[:100] if hasattr(msg, 'content') else "No content"
        print(f"  [{i}] {msg_type}: {content_preview}...")
    
    # 初始化模型
    model = ChatXAI(
        xai_api_key=os.getenv("XAI_API_KEY"),
        model="grok-4-fast-reasoning",
        temperature=0.3,
        search_parameters={
            "mode": "auto",
            "max_search_results": 20
        },
    )
    
    # 获取所有工具
    all_tools = await get_all_tools()
    
    # 绑定工具到模型
    model_with_tools = model.bind_tools(all_tools)
    
    # 处理PDF文件内容（如果有）
    def _process_file_content(item: dict) -> str | None:
        if item.get("type") != "file":
            return None
        if item.get("mimeType") == "application/pdf" and item.get("data"):
            try:
                return _load_pdf_internal(item.get("data"))
            except Exception as e:
                return f"Error processing PDF: {e}"
        return None
    
    def _extract_message_content(msgs):
        parts = []
        for m in msgs:
            content = getattr(m, "content", "")
            if isinstance(content, str):
                parts.append(content)
            elif isinstance(content, list):
                for piece in content:
                    if isinstance(piece, dict):
                        if piece.get("type") == "text" and piece.get("text"):
                            parts.append(piece.get("text"))
                        elif piece.get("type") == "file":
                            fc = _process_file_content(piece)
                            if fc:
                                parts.append(f"[PDF Content]\n{fc}")
        return "\n".join(parts)
    
    # 提取并处理消息内容
    extracted = _extract_message_content(messages)
    if messages and extracted:
        last_raw = messages[-1].content if hasattr(messages[-1], "content") else ""
        if extracted != last_raw and isinstance(messages[-1], HumanMessage):
            messages = messages[:-1] + [HumanMessage(content=extracted)]
    
    # 添加统一system prompt
    system_message = SystemMessage(content=get_unified_system_prompt())
    messages_with_system = [system_message] + messages
    
    # 调用模型
    response = await model_with_tools.ainvoke(messages_with_system)
    
    return {"messages": [response]}


# ========== Tool Execution Node ==========
async def unified_tool_node(state: UnifiedState):
    """工具执行节点"""
    messages = state["messages"]
    last_message = messages[-1]
    
    # 获取所有工具
    all_tools = await get_all_tools()
    tools_by_name = {tool.name: tool for tool in all_tools}
    
    results = []
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            tool = tools_by_name.get(tool_call["name"])
            if tool:
                try:
                    print(f"[Unified Agent] 执行工具: {tool_call['name']}")
                    # 执行工具
                    observation = await tool.ainvoke(tool_call["args"])
                    results.append(ToolMessage(
                        content=str(observation),
                        tool_call_id=tool_call["id"]
                    ))
                except Exception as e:
                    print(f"[Unified Agent] 工具执行错误: {tool_call['name']} - {e}")
                    results.append(ToolMessage(
                        content=f"工具执行错误: {str(e)}",
                        tool_call_id=tool_call["id"]
                    ))
            else:
                print(f"[Unified Agent] 未找到工具: {tool_call['name']}")
    
    return {"messages": results}


# ========== Conditional Routing ==========
def should_continue(state: UnifiedState) -> str:
    """判断是否需要继续调用工具"""
    messages = state["messages"]
    last_message = messages[-1]
    
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    return END


# ========== Build Graph ==========
graph_builder = StateGraph(UnifiedState)

# 添加节点
graph_builder.add_node("agent", unified_agent_node)
graph_builder.add_node("tool_node", unified_tool_node)

# 添加边
graph_builder.add_edge(START, "agent")
graph_builder.add_conditional_edges(
    "agent",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
graph_builder.add_edge("tool_node", "agent")

# 编译graph
unified_graph = graph_builder.compile()

print("[Unified Agent] ✅ 统一求职助手已初始化 - 整合CV分析、职位搜索、Word文档处理")
