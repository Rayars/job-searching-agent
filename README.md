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

## How to customize

1. **Define runtime context**: Modify the `Context` class in the `job_search.py` and `cv_analysis.py` file to expose the arguments you want to configure per assistant. For example, in a chatbot application you may want to define a dynamic system prompt or LLM to use. For more information on runtime context in LangGraph, [see here](https://langchain-ai.github.io/langgraph/agents/context/?h=context#static-runtime-context).

2. **Extend the graph**: The core logic of the application is defined in [job_search.py and cv_analysis.py](./src/agent/job_search.py). You can modify this file to add new nodes, edges, or change the flow of information.

## Development

While iterating on your graph in LangGraph Studio, you can edit past state and rerun your app from previous states to debug specific nodes. Local changes will be automatically applied via hot reload.

Follow-up requests extend the same thread. You can create an entirely new thread, clearing previous history, using the `+` button in the top right.

For more advanced features and examples, refer to the [LangGraph documentation](https://langchain-ai.github.io/langgraph/). These resources can help you adapt this template for your specific use case and build more sophisticated conversational agents.

LangGraph Studio also integrates with [LangSmith](https://smith.langchain.com/) for more in-depth tracing and collaboration with teammates, allowing you to analyze and optimize your chatbot's performance.

