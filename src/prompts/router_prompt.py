"""
Router prompts for the job hunting agent system.
Handles task planning and agent routing decisions.
"""


def get_planning_prompt() -> str:
    """
    Get the task planning prompt for the router.
    Optimized for fast responses with minimal tokens.
    
    Returns:
        str: The planning prompt template
    """
    return """Task router for job hunting system. Output agent names only, one per line.

Agents:
- cv_analysis: CV/resume analysis
- jobsdb: Job search
- word_mcp: Word documents
- end: End conversation

Recent context:
{context}

Examples:
"帮我分析简历" → cv_analysis
"找工作" → jobsdb
"生成简历" → word_mcp
"谢谢" → end
"分析简历然后找工作" → cv_analysis
jobsdb

If context shows job search results were found, and user wants CV, use: word_mcp
If no prior results, follow user request.

Request: {user_message}

Output:"""


def get_valid_agents() -> list[str]:
    """
    Get the list of valid agent names.
    
    Returns:
        list[str]: List of valid agent identifiers
    """
    return ["cv_analysis", "jobsdb", "word_mcp", "end"]


def get_agent_keywords() -> dict[str, list[str]]:
    """
    Get keyword mappings for agent matching.
    
    Returns:
        dict: Dictionary mapping agent names to their keywords
    """
    return {
        "cv_analysis": ["cv", "resume", "简历"],
        "jobsdb": ["job", "工作", "职位"],
        "word_mcp": ["word", "document", "文档", "docx"],
        "end": ["end", "bye", "finish", "再见"]
    }
