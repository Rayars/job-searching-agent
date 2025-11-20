import os
import sys
from pathlib import Path

import chainlit as cl
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig

# Add the src directory to the path to import agent modules
_repo_root = Path(__file__).resolve().parents[2]
_src_dir = _repo_root / "src"
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

# Import the word agent
from agent.word_MCP import get_agent


@cl.on_chat_start
async def on_chat_start():
    """初始化 Word MCP Agent 会话"""
    # 创建 Word Agent 实例
    agent = await get_agent()
    
    # 将 agent 存储在用户会话中
    cl.user_session.set("agent", agent)
    
    # 发送欢迎消息
    await cl.Message(
        content="👋 Welcome to Word Document Assistant!\n\n"
                "I can help you create, edit, and manage Word documents. "
                "Try asking me to:\n"
                "- Create a new document\n"
                "- Add content to a document\n"
                "- Format text or tables\n"
                "- Convert documents to PDF\n\n"
                "What would you like to do?"
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """处理用户消息"""
    # 从会话中获取 agent
    agent = cl.user_session.get("agent")
    
    if not agent:
        await cl.Message(content="❌ Agent not initialized. Please refresh the page.").send()
        return
    
    # 创建响应消息
    msg = cl.Message(content="")
    await msg.send()
    
    try:
        # 调用 agent 处理用户消息
        response = await agent.ainvoke(
            {"messages": [HumanMessage(content=message.content)]},
            config=RunnableConfig(callbacks=[cl.LangchainCallbackHandler()])
        )
        
        # 提取响应内容
        if response and "messages" in response and len(response["messages"]) > 0:
            last_message = response["messages"][-1]
            
            # 处理不同类型的消息内容
            if hasattr(last_message, "content"):
                content = last_message.content
            else:
                content = str(last_message)
            
            # 更新消息内容
            msg.content = content
            await msg.update()
        else:
            msg.content = "✅ Task completed successfully!"
            await msg.update()
            
    except Exception as e:
        error_msg = f"❌ Error processing request: {str(e)}"
        msg.content = error_msg
        await msg.update()
        print(f"Error: {e}")  # 日志记录