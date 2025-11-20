"""
Enhanced Job Search Agent with JobsDB Selenium Crawler
Integrates Selenium-based JobsDB crawler with the existing job search system
** need to install selenium, chromedriver and chrome browser **
"""

import os
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage
import operator
from langgraph.graph import StateGraph, START, END
from langchain_xai import ChatXAI
import sys
from pathlib import Path

# Ensure the repository `src/` folder is on sys.path
_src_dir = Path(__file__).resolve().parents[1]
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

from tools.jobsdb_selenium_crawler import search_jobsdb_tool
from tools.pdf_tools import load_pdf, _load_pdf_internal
from prompts.jobsdb_prompt import get_jobsdb_system_prompt
from langchain_core.tools import tool

def process_file_content(content_item: dict) -> str:
    """Extract and process a single file content item from message content list."""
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
    """Extract textual + PDF-derived content from a list of messages."""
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

tools = [search_jobsdb_tool, load_pdf]
tools_by_name = {tool.name: tool for tool in tools}


model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",
    temperature=0.7,
    search_parameters={
        "mode": "auto",
        "max_search_results": 20
    },
)
model_with_tools = model.bind_tools(tools)

class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int


def job_search_llm_call(state: MessagesState):
    """LLM call node with JobsDB tool support and optional PDF resume ingestion."""

    # 调试：打印收到的消息数量和类型
    messages = state["messages"]
    print(f"\n[JobsDB Agent] 收到 {len(messages)} 条消息:")
    for i, msg in enumerate(messages[-5:], start=max(0, len(messages)-5)):
        msg_type = type(msg).__name__
        content_preview = str(msg.content)[:100] if hasattr(msg, 'content') else "No content"
        print(f"  [{i}] {msg_type}: {content_preview}...")

    extracted_content = extract_message_content(state["messages"])
    system_message = SystemMessage(content=get_jobsdb_system_prompt())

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
        "messages": [model_with_tools.invoke(messages_to_send)],
        "llm_calls": state.get("llm_calls", 0) + 1
    }

def job_search_tool_node(state: MessagesState):
    """Tool execution node"""
    result = []
    last_message = state["messages"][-1]
    if not hasattr(last_message, 'tool_calls') or not last_message.tool_calls:
        return {"messages": []}
    
    for tool_call in last_message.tool_calls:
        tool = tools_by_name[tool_call["name"]]
        try:
            observation = tool.invoke(tool_call["args"])
            result.append(ToolMessage(
                content=str(observation),
                tool_call_id=tool_call["id"]
            ))
        except Exception as e:
            result.append(ToolMessage(
                content=f"Tool execution error: {str(e)}",
                tool_call_id=tool_call["id"]
            ))
    
    return {"messages": result}

def should_continue(state: MessagesState) -> str:
    """Conditional routing: determine whether to continue calling tools"""
    last_message = state["messages"][-1]
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    return END

graph = StateGraph(MessagesState)
graph.add_node("llm_call", job_search_llm_call)
graph.add_node("tool_node", job_search_tool_node)
graph.add_edge(START, "llm_call")
graph.add_conditional_edges(
    "llm_call", 
    should_continue, 
    {"tool_node": "tool_node", END: END}
)
graph.add_edge("tool_node", "llm_call")

# Compile graph (checkpointer handled by LangGraph API in deployment)
jobsdb_subgraph = graph.compile()

