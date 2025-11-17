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
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver

# ==================== Tools Configuration ====================

tools = [search_jobsdb_tool]
tools_by_name = {tool.name: tool for tool in tools}

# ==================== LLM Configuration ====================

model = ChatXAI(
    xai_api_key=os.getenv("XAI_API_KEY"),
    model="grok-4-fast-reasoning",
    temperature=0.7,
)
model_with_tools = model.bind_tools(tools)

# ==================== State Definition ====================

class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int

# ==================== Graph Nodes ====================

def llm_call(state: MessagesState):
    """LLM call node with JobsDB tool support"""
    
    # Build enhanced system message for JobsDB
    system_message = SystemMessage(content="""You are a professional job search assistant for the Hong Kong market.

You have access to a powerful Selenium-based web crawler tool `search_jobsdb_tool` that can search JobsDB.com.hk for job postings.

Key Features of the Tool:
- Uses Selenium to bypass anti-bot protection
- Retrieves real-time job listings from JobsDB Hong Kong
- Returns job title, company, location, salary, posting date, and job URL
- Optimized for Hong Kong job market

How to Use:
1. Extract keywords from the user's request (e.g., "Software Engineer", "Python Developer")
2. Extract location if specified (e.g., "Hong Kong", "Central", "Kowloon")
3. Call the search_jobsdb_tool with these parameters
4. Analyze and summarize the results for the user

Example Queries:
- "Find me Software Engineer jobs in Hong Kong"
- "What Python Developer positions are available?"
- "Search for Data Analyst jobs in Central"

Important Notes:
- The tool may take 10-30 seconds to run as it uses Selenium to load web pages
- If no results are found, suggest trying different or more general keywords
- Always provide useful analysis and insights about the job market based on results
""")
    
    messages_to_send = [system_message] + state["messages"]
    
    return {
        "messages": [
            model_with_tools.invoke(messages_to_send)
        ],
        "llm_calls": state.get("llm_calls", 0) + 1
    }

def tool_node(state: MessagesState):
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

# ==================== Build Graph ====================

graph = StateGraph(MessagesState)
graph.add_node("llm_call", llm_call)
graph.add_node("tool_node", tool_node)
graph.add_edge(START, "llm_call")
graph.add_conditional_edges(
    "llm_call", 
    should_continue, 
    {"tool_node": "tool_node", END: END}
)
graph.add_edge("tool_node", "llm_call")

# Compile graph
checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)

# ==================== Exports ====================

__all__ = ['app', 'MessagesState', 'tools']


# ==================== Interactive Mode ====================

def interactive_mode():
    """Run agent in interactive mode"""
    print("=" * 80)
    print("JobsDB Job Search Agent - Interactive Mode")
    print("Powered by Selenium Web Crawler")
    print("=" * 80)
    print("\nCommands:")
    print("  - Type your job search query")
    print("  - Type 'quit' or 'exit' to exit")
    print("  - Type 'help' for examples")
    print()
    
    thread_id = "interactive-session-1"
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break
            
            if user_input.lower() == 'help':
                print("\nExample queries:")
                print("  - Find me Software Engineer jobs in Hong Kong")
                print("  - Search for Python Developer positions")
                print("  - What Data Analyst jobs are available in Central?")
                print("  - Look for Frontend Developer jobs")
                print()
                continue
            
            if not user_input:
                continue
            
            # Create initial state
            initial_state = {
                "messages": [HumanMessage(content=user_input)],
                "llm_calls": 0
            }
            
            config = {"configurable": {"thread_id": thread_id}}
            
            print("\nAgent: ", end="", flush=True)
            
            # Stream response
            for event in app.stream(initial_state, config):
                for value in event.values():
                    if "messages" in value:
                        for msg in value["messages"]:
                            if hasattr(msg, 'content') and isinstance(msg.content, str):
                                # Only print AI messages
                                if msg.__class__.__name__ == 'AIMessage':
                                    print(msg.content)
                                elif msg.__class__.__name__ == 'ToolMessage':
                                    # Show tool execution
                                    if "Found" in msg.content:
                                        print(f"\n[Tool executed successfully]\n")
            
            print()
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")
            import traceback
            traceback.print_exc()


# ==================== Test Code ====================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        # Interactive mode
        interactive_mode()
    else:
        # Demo mode
        print("Testing JobsDB Job Search Agent...")
        print("=" * 80)
        
        test_query = "Find me Software Engineer jobs in Hong Kong"
        print(f"Query: {test_query}\n")
        
        initial_state = {
            "messages": [HumanMessage(content=test_query)],
            "llm_calls": 0
        }
        
        config = {"configurable": {"thread_id": "test-thread-1"}}
        
        try:
            for event in app.stream(initial_state, config):
                for value in event.values():
                    if "messages" in value:
                        for msg in value["messages"]:
                            if hasattr(msg, 'content'):
                                print(f"\n{msg.__class__.__name__}: {msg.content[:500]}...")
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
