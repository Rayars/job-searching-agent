import os
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage
import operator
from langgraph.graph import StateGraph, START, END
from langchain_xai import ChatXAI
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver  # 內存 checkpointer

# 定義工具
@tool
def add(a: int, b: int) -> int:
    """加法工具。"""
    return a + b

@tool
def multiply(a: int, b: int) -> int:
    """乘法工具。"""
    return a * b

@tool
def divide(a: int, b: int) -> float:
    """除法工具。"""
    return a / b

tools = [add, multiply, divide]
tools_by_name = {tool.name: tool for tool in tools}

# 初始化 xAI Grok 模型
model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",  # 或最新模型如 "grok-4-fast-reasoning"
    temperature=0
)
model_with_tools = model.bind_tools(tools)

# 定義狀態
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int

# 節點：LLM 調用
def llm_call(state: MessagesState):
    return {
        "messages": [
            model_with_tools.invoke(
                [SystemMessage(content="你是一個有幫助的助手，負責對輸入進行數學運算。使用工具來計算。")]
                + state["messages"]
            )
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