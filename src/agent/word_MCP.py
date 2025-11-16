"""
Word MCP Agent - 处理 Word 文档操作的 LangGraph Agent
通过 MCP 服务器连接到 Office Word 工具
"""

from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_xai import ChatXAI
import os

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
    
    # 调用模型
    response = await model_with_tools.ainvoke(messages)
    
    return {"messages": [response]}


# 构建 LangGraph
graph_builder = StateGraph(MessagesState)

# 添加节点
graph_builder.add_node("word_agent", word_agent_node)

# 添加边
graph_builder.add_edge(START, "word_agent")
graph_builder.add_edge("word_agent", END)

# 编译 graph
graph = graph_builder.compile()

