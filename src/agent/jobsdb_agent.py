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
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver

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

# ==================== Tools Configuration ====================

tools = [search_jobsdb_tool, load_pdf]
tools_by_name = {tool.name: tool for tool in tools}

# ==================== LLM Configuration ====================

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

# ==================== State Definition ====================

class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int

# ==================== Graph Nodes ====================

def llm_call(state: MessagesState):
    """LLM call node with JobsDB tool support and optional PDF resume ingestion."""

    extracted_content = extract_message_content(state["messages"])
    system_message = SystemMessage(content="""You are a professional job search assistant for the Hong Kong market.

You have access to a Selenium-based web crawler tool `search_jobsdb_tool` for real-time JobsDB.com.hk postings.
If the user provides a PDF (e.g., their CV), or any web content (e.g., personal web pages, job descriptions), integrate its content to tailor role suggestions and keyword extraction.

How to Use:
1. Extract keywords from the user's request (e.g., "Software Engineer", "Python Developer")
2. Extract location if specified (e.g., "Hong Kong", "Central", "Kowloon")
3. Call the search_jobsdb_tool with these parameters
4. Uses Selenium to bypass anti-bot protection
5. Analyze and summarize the results for the user

Example Queries:
- "Find me Software Engineer jobs in Hong Kong"
- "What Python Developer positions are available?"
- "Search for Data Analyst jobs in Central"

Important Notes:
- The tool may take 10-30 seconds to run as it uses Selenium to load web pages
- If no results are found, suggest trying different or more general keywords
- Suggest alternative keywords if results sparse.
- Always provide useful analysis and insights about the job market based on results
- Use resume text (if present) to infer seniority, skills, industries.
- Call `search_jobsdb_tool` with concise keywords; avoid overly long queries.
- Include analysis: match strength, missing skills, salary insights if available.                              
- Retrieves real-time job listings from Hong Kong
- Optimized for Hong Kong job market
- Returns job title, company, location, salary, posting date, and job URL
                                   
""")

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
