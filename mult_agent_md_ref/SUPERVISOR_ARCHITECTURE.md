# Supervisor Agent Architecture - Multi-Agent Pattern Implementation

## Overview

The refactored system implements the **LangChain Tool Calling Pattern** for multi-agent coordination, where a central **Supervisor Agent** coordinates specialized **Subagents** as tools.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    USER INTERFACE                           │
│              (Frontend / Agent Chat UI)                      │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                   SUPERVISOR AGENT                          │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ LLM (XAI Grok 4 Fast Reasoning)                       │  │
│  │ - Routes user requests to appropriate subagents      │  │
│  │ - Maintains conversation context                     │  │
│  │ - Aggregates results from multiple subagents         │  │
│  └───────────────────────────────────────────────────────┘  │
│                             │                                │
│  ┌──────────────┬───────────┼──────────────┬────────────┐   │
│  │              │           │              │            │   │
│  ▼              ▼           ▼              ▼            ▼   │
│ Tool: call_    Tool: call_ Tool: call_    Load       Other  │
│ jobsdb_agent   cv_analysis word_mcp       PDF        tools  │
│                agent       agent                             │
└─────┬──────────────┬──────────────┬──────────────────────────┘
      │              │              │
      ▼              ▼              ▼
 ┌──────────────────────────────────────────────────────────┐
 │          SUBAGENT SPECIALIZED WORKERS                    │
 ├──────────────────────────────────────────────────────────┤
 │                                                          │
 │  JOBSDB AGENT           CV ANALYSIS AGENT              │
 │  ├─ Job search          ├─ PDF parsing                │
 │  ├─ Job listings        ├─ Resume analysis            │
 │  ├─ Filter/ranking      ├─ HTML generation            │
 │  ├─ Details              ├─ Format suggestions         │
 │  └─ Selenium crawler    └─ PDF→HTML conversion        │
 │                                                         │
 │  WORD MCP AGENT                                        │
 │  ├─ Word document creation                            │
 │  ├─ Document editing                                  │
 │  ├─ Format conversion                                 │
 │  └─ Save operations                                   │
 │                                                        │
 └──────────────────────────────────────────────────────────┘
```

## Key Components

### 1. **Supervisor Agent** (`init_supervisor.py`)

**Role:** Central coordinator that routes requests to specialized subagents.

**Key Functions:**
- `supervisor_llm_call()` - Makes routing decisions based on user input
- `supervisor_tool_node()` - Invokes selected subagent
- `should_continue()` - Determines if workflow continues or ends

**Tools Available:**
```python
- call_jobsdb_agent()        # Search for jobs
- call_cv_analysis_agent()   # Analyze and improve CVs
- call_word_mcp_agent()      # Handle Word documents
- load_pdf()                 # Direct PDF processing
```

### 2. **JobsDB Subagent** (`jobsdb_agent.py`)

**Responsibilities:**
- Search jobs on JobsDB platform
- Extract and parse job listings
- Filter by criteria (role, salary, location)
- Return ranked results

**Invocation:** Called when user requests job search

### 3. **CV Analysis Subagent** (`cv_analysis.py`)

**Responsibilities:**
- Parse uploaded CV/resume PDFs
- Analyze CV content
- Generate improvement suggestions
- Create formatted HTML documents
- Convert HTML to PDF

**Invocation:** Called when user uploads CV or requests resume advice

### 4. **Word MCP Subagent** (`word_MCP.py`)

**Responsibilities:**
- Create Word documents
- Edit document content
- Apply formatting
- Convert between formats (Word, PDF)
- Save operations

**Invocation:** Called when user requests document operations

## Data Flow

### Example Flow 1: Job Search Request
```
User: "Search for software engineer jobs in Hong Kong"
  ↓
Supervisor Agent:
  1. Extracts intent: "search jobs"
  2. Selects: call_jobsdb_agent
  3. Passes: "Search for software engineer jobs in Hong Kong"
  ↓
JobsDB Subagent:
  1. Processes query with Selenium crawler
  2. Searches JobsDB
  3. Returns job listings
  ↓
Supervisor Agent:
  1. Receives results from JobsDB
  2. Integrates with conversation
  3. Presents to user
```

### Example Flow 2: CV Improvement Request
```
User: [Uploads CV PDF] "Help me improve this resume"
  ↓
Supervisor Agent:
  1. Extracts PDF content and text
  2. Detects: "CV improvement request"
  3. Selects: call_cv_analysis_agent
  4. Passes: PDF content + request
  ↓
CV Analysis Subagent:
  1. Parses PDF content
  2. Analyzes resume structure
  3. Generates improvements
  4. Creates HTML document
  5. Converts to PDF
  ↓
Supervisor Agent:
  1. Receives formatted CV suggestions
  2. Provides download links
  3. Returns to user
```

## Context Engineering

### Message Content Processing
The system uses sophisticated context engineering to handle multiple message formats:

1. **Native LangChain Messages** - Direct text content
2. **Agent Chat UI Format** - Messages with file attachments
3. **PDF Extraction** - Automatically extracts text from uploaded PDFs

```python
extract_message_content()     # Unified extraction
process_file_content()        # Handles file attachments
_load_pdf_internal()          # PDF parsing
```

### State Management

**Supervisor State:**
```python
class SupervisorState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]  # Accumulated messages
    llm_calls: int                                        # Call count tracking
```

**Subagent State:**
```python
class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int
```

## Tool Calling Pattern Implementation

### How Subagent Tools Work

1. **Tool Definition** - Each subagent wrapped as LangChain tool:
```python
@tool(
    name="call_jobsdb_agent",
    description="Search for jobs on JobsDB..."
)
def call_jobsdb_agent(query: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
    # Invoke subagent
    result = jobsdb_subgraph.invoke({"messages": [HumanMessage(content=query)]})
    
    # Return Command object with results
    return Command(update={
        "messages": [ToolMessage(content=..., tool_call_id=tool_call_id)]
    })
```

2. **Routing Decision** - Supervisor LLM decides which tool to call based on:
   - User intent (extracted from message)
   - Tool descriptions (guides LLM decision)
   - Conversation history

3. **Execution** - Tool invokes subagent independently
4. **State Merging** - Results merged back into supervisor state via `Command` objects

## Supervision System Prompt

**Located in:** `src/prompts/supervisor_prompt.py`

The supervisor system prompt guides the routing decisions by:
- Describing each subagent's purpose and capabilities
- Providing decision rules for when to call each agent
- Explaining how to coordinate multi-agent workflows

### Routing Rules:
- **"搜尋工作" / "看工作"** → JobsDB Agent
- **"簡歷" / "改進" / PDF uploaded** → CV Analysis Agent  
- **"Word" / "文檔" / "編輯"** → Word MCP Agent
- **Multi-step requests** → Sequential subagent calls

## Key Improvements Over Previous Implementation

| Aspect | Before | After |
|--------|--------|-------|
| **Architecture** | Isolated agents | Supervised coordination |
| **Routing** | Manual/implicit | LLM-driven intelligent routing |
| **Context** | Limited passing | Rich state propagation via Commands |
| **Error Handling** | Basic try-catch | Graceful error messages with tool_call_id |
| **State Merging** | Simple ToolMessage | Structured Command objects |
| **Extensibility** | Hard to add agents | Easy - just add `@tool` wrapper |

## Extension Points

### Adding a New Subagent

1. Create subagent graph (e.g., `src/agent/new_agent.py`)
2. Export compiled graph as `new_subgraph`
3. Import in `init_supervisor.py`:
```python
from agent.new_agent import new_subgraph
```

4. Create tool wrapper:
```python
@tool(name="call_new_agent", description="...")
def call_new_agent(query: str, tool_call_id: Annotated[str, InjectedToolCallId] = None) -> Command:
    result = new_subgraph.invoke({"messages": [HumanMessage(content=query)]})
    return Command(update={
        "messages": [ToolMessage(content=..., tool_call_id=tool_call_id)]
    })
```

5. Add to `supervisor_tools` list and update supervisor prompt

## Deployment Considerations

### State Persistence
- **Development:** Uses `MemorySaver()` for in-memory state
- **Production:** Use `SqliteSaver.from_conn_string("checkpoints.db")` for persistence

### Scalability
- Each subagent runs independently
- Can be deployed as separate services
- Supervisor can be scaled independently

### Monitoring
- LLM call counts tracked via `llm_calls` state
- Tool execution errors captured with `tool_call_id` tracking
- Message history enables debugging

## Testing the Architecture

### Manual Test
```python
from src.agent.init_supervisor import app

# Test 1: Job search
result = app.invoke({
    "messages": [HumanMessage(content="Find Python jobs in Hong Kong")]
})

# Test 2: CV improvement
result = app.invoke({
    "messages": [HumanMessage(content="Please analyze my CV and suggest improvements")]
})

# Test 3: Document creation
result = app.invoke({
    "messages": [HumanMessage(content="Create a Word document with a professional CV")]
})
```

## References

- [LangChain Multi-Agent Documentation](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph State Management](https://langchain-ai.github.io/langgraph/)
- [Tool Calling Pattern](https://docs.langchain.com/oss/python/langchain/multi-agent#tool-calling)
