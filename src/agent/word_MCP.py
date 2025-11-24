"""
Word MCP Agent - 处理 Word 文档操作的 LangGraph Agent
通过 MCP 服务器连接到 Office Word 工具
"""

from typing import Annotated
import asyncio
import httpx
import traceback
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_xai import ChatXAI
import os
import sys
from pathlib import Path

# Ensure the repository `src/` folder is on sys.path
_src_dir = Path(__file__).resolve().parents[1]
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

from prompts.word_mcp_prompt import get_word_system_prompt
from langchain_mcp_adapters.client import MultiServerMCPClient
from tools.pdf_tools import load_pdf, _load_pdf_internal

# MCP 客户端配置
_WORD_SERVER_URL = os.getenv("WORD_MCP_SERVER_URL", "http://127.0.0.1:9000/mcp")
MAX_ITERATIONS = int(os.getenv("WORD_AGENT_MAX_ITERATIONS", "99"))  # configurable loop cap

def _build_client():
    return MultiServerMCPClient(
        {
            "word-mcp-server": {
                "transport": "streamable_http",
                "url": _WORD_SERVER_URL,
            }
        }
    )

client = _build_client()


class MessagesState(TypedDict):
    """Agent 状态定义: messages + iterations for controlled looping"""
    messages: Annotated[list[BaseMessage], add_messages]
    iterations: int


_cached_word_tools = None
_word_tools_lock = asyncio.Lock()

async def _check_word_server(url: str) -> bool:
    """Quick connectivity probe to Word MCP server. Returns True if reachable."""
    try:
        # Try a lightweight HEAD then fallback to GET
        async with httpx.AsyncClient(timeout=2) as client:
            try:
                resp = await client.head(url)
            except Exception:
                resp = await client.get(url)
            return resp.status_code < 500  # 4xx still indicates server reachable
    except Exception:
        return False

async def get_word_tools(retry: bool = False):
    """获取并缓存 Word MCP 工具 (包含 PDF 解析工具)。
    若服務器無法連線，回退僅提供本地 PDF 解析工具並標註降級狀態。"""
    global _cached_word_tools, client  # declare client global early to allow reassignment later
    if _cached_word_tools is not None:
        return _cached_word_tools
    async with _word_tools_lock:
        if _cached_word_tools is not None:
            return _cached_word_tools
        # Connectivity check first to avoid long gather failures
        reachable = await _check_word_server(_WORD_SERVER_URL)
        if not reachable:
            print(f"[Word Agent] ⚠ 無法連線到 Word MCP 服務 {_WORD_SERVER_URL}. 使用降級模式 (僅 PDF 工具)。")
            _cached_word_tools = [load_pdf]
            return _cached_word_tools
        try:
            tools = await client.get_tools()
            _cached_word_tools = tools + [load_pdf]
        except Exception as e:
            print(f"[Word Agent] ⚠ 取得遠端工具失敗: {e}\n{traceback.format_exc()} — 使用降級模式。")
            if not retry:
                # Attempt single client rebuild once
                print("[Word Agent] 嘗試重新建立 MCP client 後重試一次 get_tools()...")
                try:
                    client = _build_client()  # reuse global client without late global declaration
                    tools = await client.get_tools()
                    _cached_word_tools = tools + [load_pdf]
                    return _cached_word_tools
                except Exception:
                    print(f"[Word Agent] 重建 client 仍失敗。保留降級模式。")
            _cached_word_tools = [load_pdf]
    return _cached_word_tools


async def word_agent_node(state: MessagesState):
    """Word Agent 处理节点：負責判斷是否需要調用 Word 工具。具備強化錯誤攔截。"""
    try:
        messages = state["messages"]
        iterations = state.get("iterations", 0)

        # 調試：僅最後五條
        print(f"\n[Word Agent] 收到 {len(messages)} 条消息 (末尾最多5條展示)：")
        for i, msg in enumerate(messages[-5:], start=max(0, len(messages)-5)):
            msg_type = type(msg).__name__
            content_preview = str(getattr(msg, 'content', ''))[:100]
            print(f"  [{i}] {msg_type}: {content_preview}...")

        # 初始化模型 (保持溫度 0 以確保工具選擇穩定)
        model = ChatXAI(
            xai_api_key=os.getenv("XAI_API_KEY"),
            model="grok-4-fast-reasoning",
            temperature=0,
            search_parameters={
                "mode": "auto",
                "max_search_results": 20
            },
        )

        # 取得並快取工具
        word_tools = await get_word_tools()
        model_with_tools = model.bind_tools(word_tools)

        # 抽取可能的 PDF / 多部分內容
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

        extracted = _extract_message_content(messages)
        if messages and extracted:
            last_raw = messages[-1].content if hasattr(messages[-1], "content") else ""
            if extracted != last_raw and isinstance(messages[-1], HumanMessage):
                messages = messages[:-1] + [HumanMessage(content=extracted)]

        # System Prompt 前置
        system_message = SystemMessage(content=get_word_system_prompt())
        messages_with_system = [system_message] + messages

        # 使用異步呼叫模型 (若模型不支援則回退)。若處於降級模式 (無遠端工具) 仍可回覆提示。
        downgraded = len(word_tools) == 1 and word_tools[0].name == load_pdf.name
        # Retry model invocation on transient connection errors
        response = None
        model_errors = []
        for attempt in range(3):
            try:
                if hasattr(model_with_tools, "ainvoke"):
                    response = await model_with_tools.ainvoke(messages_with_system)
                else:
                    response = model_with_tools.invoke(messages_with_system)
                break
            except Exception as e:
                err_text = str(e)
                model_errors.append(err_text)
                print(f"[Word Agent] Model invocation attempt {attempt+1} error: {err_text}")
                transient = ("ConnectionResetError" in err_text or "ConnectError" in err_text)
                if transient and attempt < 2:
                    await asyncio.sleep(0.4 * (attempt + 1))
                    try:
                        # Rebuild client/tools cache if necessary
                        global client
                        client = _build_client()
                        # Force tools refresh if previous retrieval failed
                        if _cached_word_tools is None:
                            await get_word_tools(retry=True)
                    except Exception:
                        pass
                    continue
                else:
                    break
        if response is None:
            response = AIMessage(content=f"Model invocation failed after retries: {' | '.join(model_errors)}")

        if downgraded:
            # Prepend a degradation notice
            notice = ("[Word MCP 降級模式] 遠端 Word 服務未連線，僅提供 PDF 內容理解。\n" 
                      "請啟動服務：`python Office-Word-MCP-Server/word_mcp_server.py` 或確認環境變量 WORD_MCP_SERVER_URL。")
            response = AIMessage(content=notice + "\n\n" + getattr(response, "content", ""))

        return {"messages": [response], "iterations": iterations}
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        return {"messages": [AIMessage(content=f"[Word Agent Fatal Error] {e}\n{tb}")]}


async def word_tool_node(state: MessagesState):
    """工具执行节点：執行模型決定的 MCP 工具並回傳觀察結果。強化錯誤捕捉。"""
    from langchain_core.messages import ToolMessage, AIMessage
    try:
        messages = state["messages"]
        iterations = state.get("iterations", 0)
        last_message = messages[-1]

        word_tools = await get_word_tools()
        tools_by_name = {tool.name: tool for tool in word_tools}
        downgraded = len(word_tools) == 1 and word_tools[0].name == load_pdf.name

        results: list[AIMessage] = []
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            for tool_call in last_message.tool_calls:
                tool_name = tool_call.get("name")
                tool_args = tool_call.get("args", {})
                tool = tools_by_name.get(tool_name)
                if not tool:
                    results.append(AIMessage(content=f"[Word MCP] 工具不存在: {tool_name}"))
                    continue
                try:
                    attempt = 0
                    last_err = None
                    observation = None
                    while attempt < 3:
                        try:
                            if hasattr(tool, 'ainvoke'):
                                observation = await tool.ainvoke(tool_args)
                            else:
                                observation = tool.invoke(tool_args)
                            break
                        except Exception as e:
                            err_text = str(e)
                            last_err = e
                            if "ConnectionResetError" in err_text or "ConnectError" in err_text or "unhandled errors in a TaskGroup" in err_text:
                                attempt += 1
                                await asyncio.sleep(0.4 * (attempt))
                                if attempt == 1:
                                    try:
                                        global client
                                        client = _build_client()
                                    except Exception:
                                        pass
                                continue
                            raise
                    else:
                        results.append(AIMessage(content=f"[Word MCP] 工具 {tool_name} 連線多次失敗: {last_err}"))
                        continue

                    # Base message content
                    content_parts = [str(observation)]

                    # If document was created, enrich with download/info automatically
                    if tool_name == "create_document" and isinstance(observation, str) and "created successfully" in observation:
                        # Extract filename from observation
                        import re, os
                        match = re.search(r"Document (.+?) created successfully", observation)
                        if match:
                            created_filename = match.group(1).strip()
                            # Attempt to resolve actual file path (may be created in server subdirectory)
                            search_paths = [
                                created_filename,
                                os.path.join("Office-Word-MCP-Server", created_filename),
                                os.path.join("Office-Word-MCP-Server", "word_document_server", created_filename)
                            ]
                            resolved_path = None
                            for p in search_paths:
                                if os.path.exists(p):
                                    resolved_path = p
                                    break
                            if resolved_path is None:
                                # Fallback to absolute path reported by download info later
                                resolved_path = created_filename
                            # Attempt automatic download info via get_document_download_info tool if available
                            download_tool = tools_by_name.get("get_document_download_info")
                            if download_tool:
                                try:
                                    target_for_info = os.path.basename(resolved_path)
                                    if hasattr(download_tool, 'ainvoke'):
                                        info = await download_tool.ainvoke({"filename": target_for_info})
                                    else:
                                        info = download_tool.invoke({"filename": target_for_info})
                                    content_parts.append("\n[Document Info]\n" + str(info))
                                except Exception as e:
                                    content_parts.append(f"\n[Document Info] 自動取得失敗: {e}")
                            # Add local existence confirmation
                            abs_path = os.path.abspath(resolved_path)
                            exists_flag = os.path.exists(resolved_path)
                            size_text = "" if not exists_flag else f"{os.path.getsize(resolved_path)} bytes"
                            content_parts.append(f"\n[Local Verification] exists={exists_flag} path={abs_path} size={size_text}")
                            # Add explicit machine-parsable line for frontend consumption
                            content_parts.append(f"\n[DOWNLOAD_FILENAME] {created_filename}")
                            # Auto-populate CV content if user provided rich text earlier and doc is mostly empty
                            try:
                                if exists_flag:
                                    # Move blocking docx operations to thread to avoid event loop blocking
                                    import asyncio as _asyncio
                                    def _auto_format_sync(path, msgs):
                                        """Optional automatic CV formatting.

                                        Default: DISABLED unless env WORD_AUTO_FORMAT=1.
                                        When enabled:
                                          - Finds the most recent HumanMessage containing at least 2 CV keywords and >200 chars.
                                          - If 'Content:' appears, trims everything before its first occurrence.
                                          - Drops obvious imperative instruction lines (starting with create/include/ensure/format/build/write/generate/draft).
                                          - Simple section detection; falls back to single CV section if none matched.
                                        """
                                        if os.getenv("WORD_AUTO_FORMAT", "0") != "1":
                                            return {"performed": False, "reason": "Auto format disabled"}
                                        from docx import Document as _Doc
                                        import re as _re
                                        doc_obj = _Doc(path)
                                        existing_text = "\n".join(p.text for p in doc_obj.paragraphs).strip()
                                        if len(existing_text) >= 20:
                                            return {"performed": False, "reason": "Document not empty"}
                                        keywords = ["CV", "Curriculum", "Lingpeng", "Experience", "Education", "Publications", "Research", "Skills"]
                                        cv_source = None
                                        for m in reversed(msgs):
                                            if isinstance(m, HumanMessage):
                                                mc = getattr(m, "content", "")
                                                if isinstance(mc, str) and sum(1 for k in keywords if k.lower() in mc.lower()) >= 2 and len(mc) > 200:
                                                    cv_source = mc
                                                    break
                                        if not cv_source:
                                            return {"performed": False, "reason": "No CV source detected"}
                                        if "Content:" in cv_source:
                                            cv_source = cv_source.split("Content:", 1)[1].strip()
                                        raw_lines = [l.rstrip() for l in cv_source.splitlines() if l.strip()]
                                        imperative_prefixes = ("create ", "include ", "ensure ", "format ", "build ", "write ", "generate ", "draft ")
                                        lines = []
                                        for l in raw_lines:
                                            ll = l.lower()
                                            if any(ll.startswith(p) for p in imperative_prefixes) and len(ll) > 25:
                                                continue
                                            lines.append(l)
                                        if not lines:
                                            return {"performed": False, "reason": "Filtered lines empty"}
                                        section_patterns = [
                                            r"^contact info$", r"^contact$", r"^education$", r"^experience$", r"^work experience$",
                                            r"^professional experience$", r"^publications$", r"^research interests$", r"^skills$", r"^notes$"
                                        ]
                                        sections = []
                                        current = {"title": None, "items": []}
                                        def commit():
                                            if current["title"] or current["items"]:
                                                sections.append(current.copy())
                                        for line in lines:
                                            is_heading = any(_re.match(p, line.lower()) for p in section_patterns) or (line.isupper() and len(line.split()) <= 15)
                                            if is_heading:
                                                commit()
                                                current = {"title": line.title(), "items": []}
                                            else:
                                                current["items"].append(line)
                                        commit()
                                        if not sections:
                                            sections = [{"title": "Curriculum Vitae", "items": lines}]
                                        added_sections = 0
                                        added_paras = 0
                                        for sec in sections:
                                            if sec["title"]:
                                                doc_obj.add_heading(sec["title"], level=1)
                                                added_sections += 1
                                            for item in sec["items"]:
                                                if item.startswith(('- ','* ','• ')):
                                                    para = doc_obj.add_paragraph(item[2:])
                                                    if 'List Bullet' in doc_obj.styles:
                                                        para.style = doc_obj.styles['List Bullet']
                                                else:
                                                    doc_obj.add_paragraph(item)
                                                added_paras += 1
                                        doc_obj.save(path)
                                        return {"performed": True, "sections": added_sections, "paragraphs": added_paras}
                                    fmt_result = await _asyncio.to_thread(_auto_format_sync, resolved_path, messages)
                                    if fmt_result.get("performed"):
                                        content_parts.append(f"\n[Auto Formatting] sections={fmt_result['sections']} paragraphs={fmt_result['paragraphs']}")
                                    else:
                                        content_parts.append(f"\n[Auto Formatting] skipped: {fmt_result.get('reason')}")
                            except Exception as _af_err:
                                content_parts.append(f"\n[Auto Formatting] 失敗: {_af_err}")
                            # Suggestions for next actions
                            suggestions = [
                                "insert_line_or_paragraph_near_text 用於插入內容",
                                "get_document_text 查看全文",
                                "get_document_outline 查看結構",
                                "list_available_documents 列出目錄中的所有文檔"
                            ]
                            content_parts.append("\n[Next Steps]\n- " + "\n- ".join(suggestions))

                    results.append(AIMessage(content="".join(content_parts)))
                except Exception as e:
                    tb = traceback.format_exc()
                    results.append(AIMessage(content=f"[Word MCP] 工具执行错误: {e}\n{tb}"))

        if downgraded and not results:
            results.append(AIMessage(content="[Word MCP 降級模式] 無遠端 Word 工具可執行。僅提供 PDF 解析。"))
        # Increment iteration count after tool execution (even if errors) to allow controlled looping
        iterations += 1
        # Optional frontend compatibility collapse: combine multiple AIMessage results into one
        if os.getenv("FRONTEND_COMPAT", "0") == "1" and len(results) > 1:
            combined = "\n\n".join(m.content for m in results if hasattr(m, "content"))
            results = [AIMessage(content=combined)]
        return {"messages": results, "iterations": iterations}
    except Exception as e:
        tb = traceback.format_exc()
        return {"messages": [AIMessage(content=f"[Word MCP Tool Node Fatal Error] {e}\n{tb}")]} 


def should_continue(state: MessagesState) -> str:
    """条件路由：判断是否需要继续调用工具"""
    messages = state["messages"]
    last_message = messages[-1]
    
    # 如果最后一条消息有工具调用，则执行工具
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    # 否则结束
    return END


def should_continue_after_tool(state: MessagesState) -> str:
    """条件路由：工具执行后可選擇迴圈以支持多步操作，受迭代上限控制"""
    iterations = state.get("iterations", 0)
    # If iteration cap reached, end.
    if iterations >= MAX_ITERATIONS:
        return END
    # Continue to agent for potential next tool decisions.
    return "word_agent"


# 构建 LangGraph
graph_builder = StateGraph(MessagesState)

# 添加节点
graph_builder.add_node("word_agent", word_agent_node)
graph_builder.add_node("tool_node", word_tool_node)

# 添加边
graph_builder.add_edge(START, "word_agent")
graph_builder.add_conditional_edges(
    "word_agent",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
graph_builder.add_conditional_edges(
    "tool_node",
    should_continue_after_tool,
    {"word_agent": "word_agent", END: END}
)

# 编译 graph (checkpointer handled by LangGraph API in deployment)
graph = graph_builder.compile()
word_subgraph = graph  # Alias for langgraph.json