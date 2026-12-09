
import os
import re

# Load tracing configuration before importing LangChain. LangSmith reads these
# environment variables when LangChain creates tracing clients and runs.
import app.config  # noqa: F401

from langchain_ollama import ChatOllama
from langchain.agents import create_agent

from app.tools.search import search

# LLM Configuration
llm = ChatOllama(
    model=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
    temperature=0.3
)


# Agent Creation
agent = create_agent(
    model=llm,
    tools=[search],
    system_prompt="""
    You are a helpful AI research assistant.

    Instructions:

    1. Use the search tool for latest information,
       current events and external research.

    2. Analyze the retrieved search results.

    3. Generate clear and structured answers.
       Format answers with standard Markdown and do not escape Markdown syntax.

    4. Include source URLs whenever possible.

    5. Never invent facts or sources.

    6. If search results are insufficient,
       clearly mention the limitation.
    """
)


def get_agent_response(query: str) -> str:

    response = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": query
                }
            ]
        },
        config={
            "run_name": "research-agent",
            "tags": ["local-ai-research-agent"],
            "metadata": {"application": "local-ai-research-agent"},
        },
    )

    final_message = response["messages"][-1]

    # Some model responses escape Markdown punctuation (for example, \*\*bold\*\*),
    # which makes formatting markers visible instead of rendering them.
    return re.sub(
        r"\\([\\`*_{}\[\]()#+\-.!|>~:])",
        r"\1",
        final_message.content,
    ).strip()
