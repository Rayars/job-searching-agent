# Multi-Agent System - Quick Reference

## Files Modified/Created

| File | Purpose | Changes |
|------|---------|---------|
| `src/agent/init_supervisor.py` | Supervisor agent | ✅ Refactored with subagent tools |
| `src/prompts/supervisor_prompt.py` | Routing guidance | ✅ Created new |
| `src/agent/jobsdb_agent.py` | Job search | ✅ Exported as `jobsdb_subgraph` |
| `src/agent/cv_analysis.py` | CV analysis | ✅ Exported as `CV_analysis_subgraph` |
| `src/agent/word_MCP.py` | Document ops | ✅ Exported as `word_subgraph` |

## Key Implementation Details

### 1. Subagent Tools Pattern
```python
@tool(
    name="call_jobsdb_agent",
    description="Search for jobs on JobsDB..."
)
def call_jobsdb_agent(query: str, tool_call_id: Annotated[str, InjectedToolCallId] = None) -> Command:
    # Invoke subagent
    result = jobsdb_subgraph.invoke({"messages": [HumanMessage(content=query)]})
    
    # Return Command for state merging
    return Command(update={"messages": [ToolMessage(...)]})
```

### 2. LLM Routing Decision
- Supervisor LLM receives tool descriptions
- Analyzes user request
- Automatically selects appropriate subagent
- Passes context-enriched query

### 3. State Flow
```
User Input
    ↓
Supervisor extracts & preprocesses
    ↓
Supervisor LLM routes to subagent
    ↓
Subagent executes independently
    ↓
Results returned via Command
    ↓
State merged into supervisor
    ↓
Response to user
```

## Supervisor System Prompt Key Sections

**Describes:**
- 3 subagents (JobsDB, CV Analysis, Word MCP)
- Purpose of each
- When to invoke each
- How to coordinate

**Location:** `src/prompts/supervisor_prompt.py`

## Testing Subagent Routing

```python
from src.agent.init_supervisor import app
from langchain_core.messages import HumanMessage

# Test routing to JobsDB
result = app.invoke({"messages": [
    HumanMessage(content="搜尋 Python 工作")  # Routes to JobsDB
]})

# Test routing to CV Analysis
result = app.invoke({"messages": [
    HumanMessage(content="幫我改進簡歷")  # Routes to CV Analysis
]})

# Test routing to Word MCP
result = app.invoke({"messages": [
    HumanMessage(content="用 Word 創建簡歷")  # Routes to Word MCP
]})
```

## Error Handling

All subagent tools include try-catch with meaningful error messages:

```python
try:
    result = jobsdb_subgraph.invoke(...)
except Exception as e:
    return Command(update={"messages": [
        ToolMessage(
            content=f"JobsDB Agent Error: {str(e)}",
            tool_call_id=tool_call_id
        )
    ]})
```

## Integration Points

### For Frontend Integration
- Submit requests as `HumanMessage` with text content
- If PDF attachment: use Agent Chat UI format with `file` content type
- Supervisor automatically routes and processes

### For New Subagents
1. Create subagent graph in `src/agent/`
2. Export compiled graph as `*_subgraph`
3. Import in `init_supervisor.py`
4. Create `@tool` wrapper
5. Add to `supervisor_tools` list
6. Update `supervisor_prompt.py` with routing rules

## Performance Notes

- **Supervisor model:** `grok-4-fast-reasoning` (temperature=0.7)
- **Subagent models:** Each has own configuration
- **Context engineering:** Extracts only relevant content for subagents
- **Command objects:** Enable efficient state merging

## Debugging

1. **Check routing:** Print supervisor LLM response
2. **Check subagent execution:** Review subagent state
3. **Check state merging:** Verify Command update
4. **Tool call IDs:** Ensure consistent for debugging

## Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| Subagent not called | Wrong routing decision | Check supervisor prompt descriptions |
| Empty results | Subagent execution error | Check subagent logs and error messages |
| State not merged | Command structure wrong | Verify `Command.update["messages"]` |
| Context lost | PDF extraction failed | Check `extract_message_content()` |

## Next Steps

- [ ] Test all routing paths
- [ ] Optimize tool descriptions for better routing
- [ ] Add conversation memory (thread persistence)
- [ ] Implement human-in-the-loop approval for sensitive operations
- [ ] Add monitoring/logging
- [ ] Deploy to production with SqliteSaver
