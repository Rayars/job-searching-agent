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
import asyncio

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
from prompts.router_prompt import get_planning_prompt, get_valid_agents, get_agent_keywords
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver  # 內存 checkpointer
from tools.pdf_tools import load_pdf, _load_pdf_internal

# 直接导入已编译的 subgraphs，避免 MessagesState 类型冲突
from agent.cv_analysis import app as CV_analysis_subgraph
from agent.jobsdb_agent import jobsdb_subgraph as jobsdb_subgraph
from agent.word_MCP import graph as word_subgraph


# Parent graph
class ParentState(TypedDict):
    """Parent graph state - compatible with MessagesState"""
    messages: Annotated[list[AnyMessage], operator.add]
    next_agent: str  # 下一个要调用的 agent
    task_queue: list[str]  # 待执行的任务队列


# 初始化路由 LLM
router_llm = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",
    temperature=0,
)


def route_to_agent(state: ParentState) -> dict:
    """
    Router node: 使用 LLM 分析用户输入，决定调用哪个 subagent
    支持复杂指令的任务队列规划
    """
    messages = state["messages"]
    task_queue = state.get("task_queue", [])
    
    # ==================== PDF 文件处理 ====================
    # 在路由之前处理用户上传的 PDF 文件
    processed_messages = []
    pdf_processed = False
    
    for msg in messages:
        # 只处理 HumanMessage 中的 PDF 文件
        if isinstance(msg, HumanMessage):
            msg_content = msg.content
            
            # 检查是否为 Agent Chat UI 格式（list 类型）
            if isinstance(msg_content, list):
                text_parts = []
                has_pdf = False
                
                for content_item in msg_content:
                    if isinstance(content_item, dict):
                        # 处理文本内容
                        if content_item.get("type") == "text":
                            text = content_item.get("text", "")
                            if text:
                                text_parts.append(text)
                        
                        # 处理 PDF 文件
                        elif content_item.get("type") == "file":
                            mime_type = content_item.get("mimeType", "")
                            file_data = content_item.get("data", "")
                            
                            if mime_type == "application/pdf" and file_data:
                                try:
                                    pdf_text = _load_pdf_internal(file_data)
                                    text_parts.append(f"[PDF Content]\n{pdf_text}")
                                    has_pdf = True
                                    pdf_processed = True
                                    print(f"[Router] ✓ 成功提取 PDF 内容 ({len(pdf_text)} 字符)")
                                except Exception as e:
                                    error_msg = f"[PDF Processing Error] {str(e)}"
                                    text_parts.append(error_msg)
                                    print(f"[Router] ✗ PDF 提取失败: {e}")
                
                # 如果处理了内容，创建新的 HumanMessage
                if text_parts:
                    combined_text = "\n".join(text_parts)
                    processed_messages.append(HumanMessage(content=combined_text))
                else:
                    processed_messages.append(msg)
            else:
                # 字符串内容，直接保留
                processed_messages.append(msg)
        else:
            # 非 HumanMessage，直接保留
            processed_messages.append(msg)
    
    # 使用处理后的消息
    if pdf_processed:
        messages = processed_messages
        print(f"[Router] 📄 PDF 文件已处理并合并到消息中")
    
    # ==================== 路由决策开始 ====================
    
    # 调试：打印消息信息
    print(f"\n{'='*80}")
    print(f"[Router] 开始路由决策")
    print(f"{'='*80}")
    print(f"[Router] 当前消息总数: {len(messages)}")
    print(f"[Router] 任务队列: {task_queue}")
    
    # 显示最近的消息历史
    print(f"\n[Router] 最近的消息历史:")
    for i, msg in enumerate(messages[-5:], start=max(0, len(messages)-5)):
        msg_type = type(msg).__name__
        if isinstance(msg, dict):
            msg_type = f"dict({msg.get('type', 'unknown')})"
        content_preview = str(msg.content)[:100] if hasattr(msg, 'content') else str(msg)[:100]
        print(f"  [{i}] {msg_type}: {content_preview}...")
    print()
    
    # 如果任务队列有待执行任务，直接执行下一个
    if task_queue:
        next_agent = task_queue[0]
        remaining_tasks = task_queue[1:]
        print(f"[Router] Continuing task queue: {next_agent} (remaining: {remaining_tasks})")
        result = {"next_agent": next_agent, "task_queue": remaining_tasks}
        if pdf_processed:
            result["messages"] = messages  # 传递处理后的消息
        return result
    
    # 获取最后一条用户消息
    last_user_message = ""
    last_user_msg_index = -1
    for i, msg in enumerate(reversed(messages)):
        if isinstance(msg, dict):
            # 如果是字典，检查 type 或 role 字段
            msg_type = msg.get("type") or msg.get("role") or msg.get("__type__")
            content = msg.get("content", "")
            
            print(f"[Router DEBUG] Dict message - type: {msg_type}, content preview: {str(content)[:100]}")
            
            if msg_type in ["human", "user", "HumanMessage"]:
                last_user_message = content
                last_user_msg_index = len(messages) - 1 - i
                print(f"[Router DEBUG] Found user message in dict at index {last_user_msg_index}: {last_user_message[:200]}")
                break
        elif isinstance(msg, HumanMessage):
            last_user_message = msg.content
            last_user_msg_index = len(messages) - 1 - i
            print(f"[Router DEBUG] Found HumanMessage at index {last_user_msg_index}: {last_user_message[:200]}")
            break
    
    # 检查是否有新的用户消息（在最后一个 AI 消息之后）
    # 如果最后的消息是 AI 消息，说明 subagent 已经回复，应该等待新的用户输入
    if messages and last_user_msg_index >= 0:
        # 检查用户消息后是否还有 AI 响应
        has_ai_response_after = False
        for msg in messages[last_user_msg_index + 1:]:
            msg_type = None
            if isinstance(msg, dict):
                msg_type = msg.get("type") or msg.get("role") or msg.get("__type__")
            elif hasattr(msg, 'type'):
                msg_type = msg.type
            
            if msg_type in ["ai", "assistant", "AIMessage"]:
                has_ai_response_after = True
                break
        
        if has_ai_response_after:
            print("[Router] ⏸️  AI has already responded to last user message, waiting for new input")
            result = {"next_agent": "end", "task_queue": []}
            if pdf_processed:
                result["messages"] = messages  # 传递处理后的消息
            return result
    
    # 如果没有用户消息，结束对话
    if not last_user_message:
        print("[Router] ❌ No user message found, ending conversation")
        print(f"[Router DEBUG] Sample message structure: {messages[-1] if messages else 'No messages'}")
        result = {"next_agent": "end", "task_queue": []}
        if pdf_processed:
            result["messages"] = messages  # 传递处理后的消息
        return result
    
    # 获取任务规划提示词
    planning_prompt = get_planning_prompt()
    
    # 构建上下文：包含最近的对话历史（用户消息 + AI 响应）
    context_messages = []
    for msg in messages[max(0, last_user_msg_index - 2):]:  # 获取用户消息前2条和之后的所有消息
        if isinstance(msg, dict):
            msg_type = msg.get("type") or msg.get("role", "unknown")
            content = msg.get("content", "")
        else:
            msg_type = type(msg).__name__
            content = msg.content if hasattr(msg, 'content') else str(msg)
        
        # 限制每条消息的长度
        content_str = str(content)[:500]
        context_messages.append(f"[{msg_type}] {content_str}")
    
    context_str = "\n".join(context_messages[-5:])  # 只保留最近5条消息
    
    # 调用 LLM 进行任务规划（传入完整上下文）
    planning_message = planning_prompt.format(
        user_message=last_user_message,
        context=context_str if context_messages else "无历史记录"
    )
    
    print(f"[Router] 📋 任务规划输入:")
    print(f"  - 用户消息: {last_user_message[:100]}...")
    print(f"  - 上下文消息数: {len(context_messages)}")
    
    response = router_llm.invoke([HumanMessage(content=planning_message)])
    
    print(f"[Router] 🤖 LLM 响应: {response.content}")
    
    # 解析任务序列
    lines = [line.strip().lower() for line in response.content.strip().split('\n') if line.strip()]
    valid_agents = get_valid_agents()
    agent_keywords = get_agent_keywords()
    
    # 过滤并验证任务
    tasks = []
    for line in lines:
        # 尝试匹配有效的 agent 名称
        matched = False
        for agent in valid_agents:
            if agent in line:
                tasks.append(agent)
                matched = True
                break
        
        # 如果没有匹配，尝试关键词匹配
        if not matched:
            for agent, keywords in agent_keywords.items():
                if any(keyword in line for keyword in keywords):
                    tasks.append(agent)
                    break
    
    # 如果没有识别到任何任务，默认使用 jobsdb
    if not tasks:
        tasks = ["jobsdb"]
    
    # 第一个任务立即执行，其余进入队列
    next_agent = tasks[0]
    task_queue = tasks[1:]
    
    print(f"[Router] ✅ 任务计划: {tasks}")
    print(f"[Router] ▶️  立即执行: {next_agent}")
    print(f"[Router] 📝 任务队列: {task_queue}")
    print(f"{'='*80}\n")
    
    result = {"next_agent": next_agent, "task_queue": task_queue}
    if pdf_processed:
        result["messages"] = messages  # 传递处理后的消息
    return result


def call_cv_subgraph(state: ParentState) -> dict:
    """调用 CV 分析 subgraph"""
    print(f"\n[Parent] Calling CV Analysis subgraph...")
    print(f"[Parent] 传入消息数: {len(state['messages'])}")
    for i, msg in enumerate(state['messages'][-3:], start=max(0, len(state['messages'])-3)):
        msg_type = type(msg).__name__
        content_preview = str(msg.content)[:80] if hasattr(msg, 'content') else "No content"
        print(f"  [{i}] {msg_type}: {content_preview}...")
    
    subgraph_state = {"messages": state["messages"]}
    result = CV_analysis_subgraph.invoke(subgraph_state)
    
    print(f"[Parent] CV Analysis 返回消息数: {len(result['messages'])}")
    return {"messages": result["messages"]}


def call_jobsdb_subgraph(state: ParentState) -> dict:
    """调用 JobsDB 搜索 subgraph"""
    print(f"\n[Parent] Calling JobsDB subgraph...")
    print(f"[Parent] 传入消息数: {len(state['messages'])}")
    for i, msg in enumerate(state['messages'][-3:], start=max(0, len(state['messages'])-3)):
        msg_type = type(msg).__name__
        content_preview = str(msg.content)[:80] if hasattr(msg, 'content') else "No content"
        print(f"  [{i}] {msg_type}: {content_preview}...")
    
    subgraph_state = {"messages": state["messages"]}
    result = jobsdb_subgraph.invoke(subgraph_state)
    
    print(f"[Parent] JobsDB 返回消息数: {len(result['messages'])}")
    return {"messages": result["messages"]}


def call_word_subgraph(state: ParentState) -> dict:
    """调用 Word MCP subgraph (异步包装)"""
    print(f"\n[Parent] Calling Word MCP subgraph...")
    print(f"[Parent] 传入消息数: {len(state['messages'])}")
    for i, msg in enumerate(state['messages'][-3:], start=max(0, len(state['messages'])-3)):
        msg_type = type(msg).__name__
        content_preview = str(msg.content)[:80] if hasattr(msg, 'content') else "No content"
        print(f"  [{i}] {msg_type}: {content_preview}...")
    
    subgraph_state = {"messages": state["messages"]}
    
    # 使用 asyncio 运行异步 subgraph
    try:
        # 获取或创建事件循环
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # 异步调用 subgraph
        result = loop.run_until_complete(word_subgraph.ainvoke(subgraph_state))
        print(f"[Parent] Word MCP 返回消息数: {len(result['messages'])}")
        return {"messages": result["messages"]}
    except Exception as e:
        print(f"[Parent] Error calling word subgraph: {e}")
        from langchain_core.messages import AIMessage
        error_msg = AIMessage(content=f"Word MCP 服务暂时不可用: {str(e)}")
        return {"messages": [error_msg]}


def route_after_decision(state: ParentState) -> str:
    """条件路由：根据 router 的决策分发到对应的 subgraph 或结束"""
    next_agent = state.get("next_agent", "jobsdb")
    print(f"[Parent] Routing to: {next_agent}")
    
    # 如果 next_agent 是 "end"，则返回 END 结束流程
    if next_agent == "end":
        return END
    
    return next_agent


# 构建 Parent Graph
parent_builder = StateGraph(ParentState)

# 添加节点
parent_builder.add_node("router", route_to_agent)
parent_builder.add_node("cv_analysis", call_cv_subgraph)
parent_builder.add_node("jobsdb", call_jobsdb_subgraph)
parent_builder.add_node("word_mcp", call_word_subgraph)

# 添加边
parent_builder.add_edge(START, "router")
parent_builder.add_conditional_edges(
    "router",
    route_after_decision,
    {
        "cv_analysis": "cv_analysis",
        "jobsdb": "jobsdb",
        "word_mcp": "word_mcp",
        END: END
    }
)
parent_builder.add_edge("cv_analysis", "router")
parent_builder.add_edge("jobsdb", "router")
parent_builder.add_edge("word_mcp", "router")

# 编译 parent graph
checkpointer = MemorySaver()
graph = parent_builder.compile()