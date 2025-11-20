# Code Changes: Before & After Comparison

## Overview
This document shows the key changes made to implement the LangChain multi-agent supervisor pattern.

---

## 1. IMPORTS - What Changed

### ❌ BEFORE
```python
import os
import base64
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage
import operator
from langgraph.graph import StateGraph, START, END
from langchain_xai import ChatXAI
import sys
from pathlib import Path
from prompts.job_search_prompt import get_system_message
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
import fitz
```

### ✅ AFTER
```python
import os
import base64
from typing_extensions import TypedDict, Annotated
from langchain_core.messages import AnyMessage, SystemMessage, HumanMessage, ToolMessage, AIMessage  # Added AIMessage
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command  # NEW - for state merging
from langchain_xai import ChatXAI
import sys
from pathlib import Path
from langchain_core.tools import tool
from langchain_core.tools.base import InjectedToolCallId  # NEW - for tool call tracking
from langgraph.checkpoint.memory import MemorySaver
import fitz

from prompts.job_search_prompt import get_system_message
from prompts.supervisor_prompt import get_supervisor_system_prompt  # NEW - supervisor routing

# NEW - import subagent graphs
from agent.jobsdb_agent import jobsdb_subgraph
from agent.cv_analysis import CV_analysis_subgraph
from agent.word_MCP import word_subgraph
```

**Key Additions:**
- `Command` - for structured state updates
- `InjectedToolCallId` - for tool call correlation
- `get_supervisor_system_prompt` - routing guidance
- Subagent graph imports

---

## 2. TOOL DEFINITIONS - New Subagent Tools

### ❌ BEFORE
```python
@tool
def load_pdf(base64_data: str) -> str:
    """載入 PDF 文件從 base64 編碼字串並返回其文字內容。"""
    return _load_pdf_internal(base64_data)

tools = [load_pdf]
tools_by_name = {tool.name: tool for tool in tools}
```

### ✅ AFTER (NEW STRUCTURE)
```python
@tool
def load_pdf(base64_data: str) -> str:
    """載入 PDF 文件從 base64 編碼字串並返回其文字內容。"""
    return _load_pdf_internal(base64_data)


# NEW: Subagent 1 - JobsDB Search
@tool(
    name="call_jobsdb_agent",
    description="搜尋 JobsDB 上的工作機會。用於用戶想要找工作、搜尋特定職位、瀏覽招聘資訊時調用。"
)
def call_jobsdb_agent(query: str, tool_call_id: Annotated[str, InjectedToolCallId] = None) -> Command:
    """Call the JobsDB search subagent."""
    try:
        result = jobsdb_subgraph.invoke({
            "messages": [HumanMessage(content=query)]
        })
        final_message = result["messages"][-1]
        response_content = final_message.content if hasattr(final_message, 'content') else str(final_message)
        
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"[JobsDB Agent Result]\n{response_content}",
                    tool_call_id=tool_call_id or "jobsdb_call"
                )
            ]
        })
    except Exception as e:
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"JobsDB Agent Error: {str(e)}",
                    tool_call_id=tool_call_id or "jobsdb_call"
                )
            ]
        })


# NEW: Subagent 2 - CV Analysis
@tool(
    name="call_cv_analysis_agent",
    description="分析和改進簡歷。用於用戶上傳簡歷 PDF、要求改進簡歷時調用。"
)
def call_cv_analysis_agent(query: str, tool_call_id: Annotated[str, InjectedToolCallId] = None) -> Command:
    """Call the CV analysis subagent."""
    try:
        result = CV_analysis_subgraph.invoke({
            "messages": [HumanMessage(content=query)]
        })
        final_message = result["messages"][-1]
        response_content = final_message.content if hasattr(final_message, 'content') else str(final_message)
        
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"[CV Analysis Agent Result]\n{response_content}",
                    tool_call_id=tool_call_id or "cv_analysis_call"
                )
            ]
        })
    except Exception as e:
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"CV Analysis Agent Error: {str(e)}",
                    tool_call_id=tool_call_id or "cv_analysis_call"
                )
            ]
        })


# NEW: Subagent 3 - Word MCP
@tool(
    name="call_word_mcp_agent",
    description="操作 Word 文檔。用於用戶要求建立或編輯文檔、保存為特定格式時調用。"
)
def call_word_mcp_agent(query: str, tool_call_id: Annotated[str, InjectedToolCallId] = None) -> Command:
    """Call the Word MCP subagent."""
    try:
        result = word_subgraph.invoke({
            "messages": [HumanMessage(content=query)]
        })
        final_message = result["messages"][-1]
        response_content = final_message.content if hasattr(final_message, 'content') else str(final_message)
        
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"[Word MCP Agent Result]\n{response_content}",
                    tool_call_id=tool_call_id or "word_mcp_call"
                )
            ]
        })
    except Exception as e:
        return Command(update={
            "messages": [
                ToolMessage(
                    content=f"Word MCP Agent Error: {str(e)}",
                    tool_call_id=tool_call_id or "word_mcp_call"
                )
            ]
        })
```

**Key Changes:**
- Added 3 new tool wrappers for subagents
- Each returns `Command` object, not simple strings
- Includes `tool_call_id` for correlation
- Descriptive names and purposes for routing
- Error handling with meaningful messages

---

## 3. STATE DEFINITION - Added Supervisor State

### ❌ BEFORE
```python
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int
```

### ✅ AFTER
```python
# Keep original state for subagents
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int

# NEW: Supervisor-specific state
class SupervisorState(TypedDict):
    """State for the supervisor agent"""
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int
```

---

## 4. MODEL CONFIGURATION - Supervisor Model Setup

### ❌ BEFORE
```python
model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",
    temperature=1,  # High temperature
    search_parameters={
        "mode": "auto",
        "max_search_results": 20
    },
)
model_with_tools = model.bind_tools(tools)
```

### ✅ AFTER (NEW SUPERVISOR MODEL)
```python
# NEW: Dedicated supervisor model
supervisor_model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",
    temperature=0.7,  # CHANGED: Lower temperature for routing decisions
    search_parameters={
        "mode": "auto",
        "max_search_results": 20
    },
)

# NEW: Supervisor tools (subagent tools only)
supervisor_tools = [call_jobsdb_agent, call_cv_analysis_agent, call_word_mcp_agent]
supervisor_model_with_tools = supervisor_model.bind_tools(supervisor_tools)
```

**Key Changes:**
- Separate model instance for supervisor
- Lower temperature (0.7 vs 1.0) for more deterministic routing
- Tools changed from `[load_pdf]` to subagent tools
- Explicit `supervisor_tools` list

---

## 5. GRAPH NODES - Complete Replacement

### ❌ BEFORE
```python
# Generic LLM node
def llm_call(state: MessagesState):
    extracted_content = extract_message_content(state["messages"])
    system_message = get_system_message()
    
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

# Generic tool node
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
```

### ✅ AFTER (SUPERVISOR-SPECIFIC NODES)
```python
# NEW: Supervisor LLM node - focused on routing
def supervisor_llm_call(state: SupervisorState):
    """Supervisor LLM node - determines which subagent to call."""
    extracted_content = extract_message_content(state["messages"])
    
    # NEW: Use supervisor-specific prompt
    system_message = SystemMessage(content=get_supervisor_system_prompt())
    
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


# NEW: Supervisor tool node - handles Command objects
def supervisor_tool_node(state: SupervisorState):
    """Tool execution node - invokes the selected subagent."""
    result = []
    last_message = state["messages"][-1]
    
    if not hasattr(last_message, 'tool_calls') or not last_message.tool_calls:
        return {"messages": []}
    
    tools_by_name = {tool.name: tool for tool in supervisor_tools}
    
    for tool_call in last_message.tool_calls:
        if tool_call["name"] in tools_by_name:
            tool = tools_by_name[tool_call["name"]]
            try:
                # NEW: Invoke tool - handles Command objects
                observation = tool.invoke(tool_call["args"])
                
                # NEW: Check if tool returns Command object
                if isinstance(observation, Command):
                    result.extend(observation.update.get("messages", []))
                else:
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


# NEW: Routing decision with proper typing
def should_continue(state: SupervisorState) -> str:
    """Conditional routing - determines if tool should be executed or workflow ends."""
    last_message = state["messages"][-1]
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tool_node"
    return END
```

**Key Changes:**
- Node functions now use `SupervisorState` instead of generic `MessagesState`
- Uses supervisor-specific system prompt
- Handles `Command` objects from subagent tools
- Proper error handling for tool execution
- Clear routing logic

---

## 6. GRAPH CONSTRUCTION - New Structure

### ❌ BEFORE
```python
# Simple 2-node graph
graph = StateGraph(MessagesState)
graph.add_node("llm_call", llm_call)
graph.add_node("tool_node", tool_node)
graph.add_edge(START, "llm_call")
graph.add_conditional_edges("llm_call", should_continue, {"tool_node": "tool_node", END: END})
graph.add_edge("tool_node", "llm_call")

checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)
```

### ✅ AFTER (SUPERVISOR GRAPH)
```python
# NEW: Supervisor-specific graph builder
supervisor_graph = StateGraph(SupervisorState)

# Add supervisor nodes
supervisor_graph.add_node("llm_call", supervisor_llm_call)
supervisor_graph.add_node("tool_node", supervisor_tool_node)

# Add edges with clear flow
supervisor_graph.add_edge(START, "llm_call")
supervisor_graph.add_conditional_edges(
    "llm_call",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
supervisor_graph.add_edge("tool_node", "llm_call")

# Compile with checkpointer
checkpointer = MemorySaver()  # For production: SqliteSaver.from_conn_string("checkpoints.db")
app = supervisor_graph.compile(checkpointer=checkpointer)
```

**Key Changes:**
- Renamed `graph` → `supervisor_graph` for clarity
- Uses `SupervisorState` instead of generic state
- Comments indicating production alternatives
- Clearer semantic naming

---

## Summary of Changes

| Aspect | Before | After |
|--------|--------|-------|
| **Tools** | 1 (`load_pdf`) | 4 (+ 3 subagents) |
| **System Prompt** | Single general | Supervisor-specific routing |
| **State** | Generic `MessagesState` | Dedicated `SupervisorState` |
| **Model Temperature** | 1.0 (creative) | 0.7 (deterministic) |
| **Return Type** | `ToolMessage` | `Command` objects |
| **Error Handling** | Basic try-catch | Structured error messages |
| **Graph Nodes** | 2 generic | 2 supervisor-focused |
| **Tool Execution** | Direct invoke | Command-aware handling |
| **Extensibility** | Hard-coded | Tool-based (easy to extend) |

---

## File Created

**New File:** `src/prompts/supervisor_prompt.py`
- Contains routing guidance system prompt
- Describes each subagent
- Provides decision rules

This file is critical for controlling how the supervisor routes requests to subagents.
