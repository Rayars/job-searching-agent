"""
Word MCP Agent - 处理 Word 文档操作的 LangGraph Agent
通过 MCP 服务器连接到 Office Word 工具
"""

from typing import Annotated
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

# MCP 客户端配置
client = MultiServerMCPClient(
    {
        "word-mcp-server": {
            "transport": "streamable_http",
            "url": "http://localhost:9000/mcp",
        }
    }
)


class MessagesState(TypedDict):
    """Agent 状态定义"""
    messages: Annotated[list[BaseMessage], add_messages]


async def get_word_tools():
    """获取 Word MCP 工具"""
    tools = await client.get_tools()
    return tools


async def word_agent_node(state: MessagesState):
    """
    Word Agent 处理节点
    使用 XAI 模型和 Word MCP 工具处理用户请求
    """
    messages = state["messages"]
    
    # 初始化模型
    model = ChatXAI(
        xai_api_key=os.getenv("XAI_API_KEY"),
        model="grok-4-fast-reasoning",
        temperature=0
    )
    
    # 获取 Word 工具
    word_tools = await get_word_tools()
    
    # 绑定工具到模型
    model_with_tools = model.bind_tools(word_tools)
    
    # 添加 system prompt
    system_prompt = get_word_system_prompt()
    system_message = SystemMessage(content=system_prompt)
    
    # 将 system message 添加到消息列表开头
    messages_with_system = [system_message] + messages
    
    # 调用模型
    response = await model_with_tools.ainvoke(messages_with_system)
    
    return {"messages": [response]}


async def tool_node(state: MessagesState):
    """工具执行节点"""
    from langchain_core.messages import ToolMessage
    
    messages = state["messages"]
    last_message = messages[-1]
    
    # 获取工具
    word_tools = await get_word_tools()
    tools_by_name = {tool.name: tool for tool in word_tools}
    
    results = []
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            tool = tools_by_name.get(tool_call["name"])
            if tool:
                try:
                    # 执行工具
                    observation = await tool.ainvoke(tool_call["args"])
                    results.append(ToolMessage(
                        content=str(observation),
                        tool_call_id=tool_call["id"]
                    ))
                except Exception as e:
                    results.append(ToolMessage(
                        content=f"工具执行错误: {str(e)}",
                        tool_call_id=tool_call["id"]
                    ))
    
    return {"messages": results}


def should_continue(state: MessagesState) -> str:
    """条件路由：判断是否需要继续调用工具"""
    messages = state["messages"]
    last_message = messages[-1]
    
    # 如果最后一条消息有工具调用，则执行工具
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    # 否则结束
    return END


# 构建 LangGraph
graph_builder = StateGraph(MessagesState)

# 添加节点
graph_builder.add_node("word_agent", word_agent_node)
graph_builder.add_node("tool_node", tool_node)

# 添加边
graph_builder.add_edge(START, "word_agent")
graph_builder.add_conditional_edges(
    "word_agent",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
graph_builder.add_edge("tool_node", "word_agent")

# 编译 graph
graph = graph_builder.compile()