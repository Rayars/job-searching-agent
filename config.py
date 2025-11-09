import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API 密钥
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    SERPER_API_KEY = os.getenv("SERPER_API_KEY")
    
    # 模型配置
    MODEL_NAME = "gpt-3.5-turbo"
    MODEL_TEMPERATURE = 0.8
    
    # Agent 配置
    MAX_ITERATIONS = 5
    VERBOSE = True
    
    # 工具配置
    TOOL_TIMEOUT = 30