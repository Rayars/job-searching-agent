# New LangGraph Project

[![CI](https://github.com/langchain-ai/new-langgraph-project/actions/workflows/unit-tests.yml/badge.svg)](https://github.com/langchain-ai/new-langgraph-project/actions/workflows/unit-tests.yml)
[![Integration Tests](https://github.com/langchain-ai/new-langgraph-project/actions/workflows/integration-tests.yml/badge.svg)](https://github.com/langchain-ai/new-langgraph-project/actions/workflows/integration-tests.yml)

This template demonstrates a simple application implemented using [LangGraph](https://github.com/langchain-ai/langgraph), designed for showing how to get started with [LangGraph Server](https://langchain-ai.github.io/langgraph/concepts/langgraph_server/#langgraph-server) and using [LangGraph Studio](https://langchain-ai.github.io/langgraph/concepts/langgraph_studio/), a visual debugging IDE.

<div align="center">
  <img src="./static/studio_ui.png" alt="Graph view in LangGraph studio UI" width="75%" />
</div>

The core logic defined in `src/agent/job_search.py`, showcases an single-step application that responds with a fixed string and the configuration provided.

You can extend this graph to orchestrate more complex agentic workflows that can be visualized and debugged in LangGraph Studio.

## Getting Started

1. Install dependencies, along with the [LangGraph CLI](https://langchain-ai.github.io/langgraph/concepts/langgraph_cli/), which will be used to run the server.

```bash
cd path/to/your/app
pip install -e . "langgraph-cli[inmem]"
pip install -U langchain-xai
pip install fastapi
pip install uvicorn
pip install pdfkit
pip install pdf2docx

Download and excute wkhtmltopdf in your local computer -- https://wkhtmltopdf.org/downloads.html

After installed wkhtmltopdf, use below conmmand to verify
wkhtmltopdf --version

If cannot verify, please set the environment varialbe by below command
$env:PATH += ";C:\Program Files\wkhtmltopdf\bin"
```

2. (Optional) Customize the code and project as needed. Create a `.env` file if you need to use secrets.

```bash
[I have done it. Can skip this part]
cp .env.example .env
```

If you want to enable LangSmith tracing, add your LangSmith API key to the `.env` file.


```text
[I have done it. Can skip this part]
# .env
LANGSMITH_API_KEY=lsv2...

[This part need to verify your wkhtmltopdf install path]
WKHTMLTOPDF_PATH=C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe
```

3. Start the LangGraph Server and file server.

```shell
langgraph dev
python file_server.py
```

4. Assess LangChain Agent Chat UI to open frontend


```bash
[New method]
Open the /static/index.html

[Old method]
4.1 Access this link: https://agentchat.vercel.app/

4.2 Deployment URL = http://localhost:2024

4.3 For better handling, there are 2 agents separated. You can either input 1 UUID to test
    Assistant / Grpah ID = job_agent / cv_agent

4.4 Continue to start testing frontend
```

For more information on getting started with LangGraph Server, [see here](https://langchain-ai.github.io/langgraph/tutorials/langgraph-platform/local-server/).

## 🕷️ Web Crawler Tools - Job Search

### Overview

This project includes powerful web crawler tools for searching job websites. All tools are fully integrated with LangChain and can be used in your agents.

### Features

#### JobsDB Crawler (Selenium-based) 🆕
✅ **JobsDB Hong Kong**: Specialized crawler for JobsDB using Selenium  
✅ **Smart automation**: Handles anti-bot protection automatically  
✅ **Detailed extraction**: Title, company, location, salary, full description  
✅ **Flexible search**: Support keyword and location filtering  
✅ **LangChain integration**: Ready-to-use LangChain Tool  

### Quick Start

#### JobsDB Crawler (Recommended for HK market)

1. **Install dependencies**:
```bash
pip install selenium langchain-core pydantic
sudo apt-get install chromium-browser chromium-chromedriver
```

2. **Basic usage**:
```python
from src.tools import search_jobsdb

# Search jobs on JobsDB
jobs = search_jobsdb(
    keyword="python developer",
    location="Hong Kong",
    headless=True,
    max_jobs=10
)

for job in jobs:
    print(f"{job['title']} @ {job['company']}")
    print(f"Salary: {job['salary']}")
```

3. **Use as LangChain Tool**:
```python
from src.tools import create_jobsdb_crawler_tool
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI

# Create tool and agent
jobsdb_tool = create_jobsdb_crawler_tool(headless=True, max_jobs=10)
llm = ChatOpenAI(model="gpt-4")
agent = create_react_agent(llm, tools=[jobsdb_tool])

# Use agent
result = agent.invoke({
    "messages": [("user", "Find Python jobs in Hong Kong on JobsDB")]
})
```

#### URL Format
JobsDB uses the following URL patterns:
- Keyword only: `https://hk.jobsdb.com/python-developer-jobs`
- Keyword + Location: `https://hk.jobsdb.com/python-developer-jobs/in-hong-kong`

### Configuration

Update `config.yaml` for web crawler settings:
```yaml
job_websites:
  linkedin:
    name: "LinkedIn"
    base_url: "https://www.linkedin.com"
    enabled: true
  
  JobSDB:
    name: "JobSDB"
    base_url: "https://hk.jobsdb.com/"
    enabled: true

crawler_settings:
  timeout: 30
  max_jobs_per_site: 20
```

### Testing

```bash
# Test JobsDB crawler
python tests/test_jobsdb_crawler.py

# Quick demo
python demo_jobsdb_crawler.py

# Run general web crawler tests
python tests/test_web_crawler.py
```

### Data Format

JobsDB crawler returns:
```python
{
    'title': 'Senior Python Developer',
    'company': 'Tech Company Ltd',
    'location': 'Hong Kong',
    'salary': 'HK$40,000 - HK$60,000',
    'job_type': 'Full-time',
    'posted_date': '2 days ago',
    'description': 'Job summary...',
    'url': 'https://hk.jobsdb.com/job/...',
    
    # When get_details=True
    'full_description': 'Full job description...',
    'requirements': [...],
    'responsibilities': [...]
}
```

General crawler format:
- 职位名称 (Job Title)
- 来源网站 (Source Website)
- 职位URL (Job URL)
- 薪资范围 (Salary Range)
- 工作城市 (Location)
- 职位描述 (Description)
- 候选人要求 (Requirements)
- 关键技术栈 (Tech Stack)

### Documentation

- 📖 [JobsDB Crawler Guide](docs/JOBSDB_CRAWLER_GUIDE.md) 🆕
- 📖 [Web Crawler Usage Guide](docs/WEB_CRAWLER_USAGE.md)
- 📋 [Implementation Summary](IMPLEMENTATION_SUMMARY.md)
- 🎬 [Demo Script](DEMO_SCRIPT.md)
- 🔍 [Quick Reference](QUICK_REFERENCE.py)

### Test Results

```
✅ All tests passed: 5/5
- Crawler initialization ✓
- Config loading ✓
- Job search ✓
- LangChain tool ✓
- City filtering ✓
```

## How to customize

1. **Define runtime context**: Modify the `Context` class in the `job_search.py` and `cv_analysis.py` file to expose the arguments you want to configure per assistant. For example, in a chatbot application you may want to define a dynamic system prompt or LLM to use. For more information on runtime context in LangGraph, [see here](https://langchain-ai.github.io/langgraph/agents/context/?h=context#static-runtime-context).

2. **Extend the graph**: The core logic of the application is defined in [job_search.py and cv_analysis.py](./src/agent/job_search.py). You can modify this file to add new nodes, edges, or change the flow of information.

## Development

While iterating on your graph in LangGraph Studio, you can edit past state and rerun your app from previous states to debug specific nodes. Local changes will be automatically applied via hot reload.

Follow-up requests extend the same thread. You can create an entirely new thread, clearing previous history, using the `+` button in the top right.

For more advanced features and examples, refer to the [LangGraph documentation](https://langchain-ai.github.io/langgraph/). These resources can help you adapt this template for your specific use case and build more sophisticated conversational agents.

LangGraph Studio also integrates with [LangSmith](https://smith.langchain.com/) for more in-depth tracing and collaboration with teammates, allowing you to analyze and optimize your chatbot's performance.

