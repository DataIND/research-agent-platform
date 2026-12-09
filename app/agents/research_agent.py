import json
import os
import re
from collections.abc import Iterator
from typing import Any

# Load tracing configuration before importing LangChain. LangSmith reads these
# environment variables when LangChain creates tracing clients and runs.
import app.config  # noqa: F401

from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage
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

RUN_CONFIG = {
    "run_name": "research-agent",
    "tags": ["local-ai-research-agent"],
    "metadata": {"application": "local-ai-research-agent"},
}

# Fenced code blocks (``` or ~~~) and inline code spans are left untouched when
# cleaning up a response, so backslashes inside code survive.
_CODE_PATTERN = re.compile(r"(```.*?```|~~~.*?~~~|`[^`\n]+`)", re.DOTALL)
_ESCAPED_MARKDOWN = re.compile(r"\\([`*_{}\[\]()#+\-.!|>~])")
_THINKING = re.compile(r"<think>.*?</think>", re.DOTALL)


def clean_markdown(text: str) -> str:
    """Undo escaped Markdown punctuation outside code.

    Some model responses escape Markdown punctuation (for example,
    \\*\\*bold\\*\\*), which makes formatting markers visible instead of
    rendering them. Text inside code blocks and inline code is kept as is.
    """
    text = _THINKING.sub("", text)
    parts = _CODE_PATTERN.split(text)
    # re.split with a capturing group puts the code segments at odd indices.
    for index in range(0, len(parts), 2):
        parts[index] = _ESCAPED_MARKDOWN.sub(r"\1", parts[index])
    return "".join(parts).strip()


def _message_text(message: Any) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    # Content can also be a list of blocks; keep only the text blocks.
    return "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
    )


def _sources_from_tool_message(message: ToolMessage) -> list[dict[str, str]]:
    try:
        results = json.loads(_message_text(message))
    except (TypeError, ValueError):
        # Error strings such as "Search service error: ..." are not JSON.
        return []
    if not isinstance(results, list):
        return []
    return [
        {"title": item.get("title") or item["url"], "url": item["url"]}
        for item in results
        if isinstance(item, dict) and item.get("url")
    ]


def extract_sources(messages: list[Any]) -> list[dict[str, str]]:
    """Collect the unique search results the agent saw during a run."""
    sources: dict[str, dict[str, str]] = {}
    for message in messages:
        if isinstance(message, ToolMessage):
            for source in _sources_from_tool_message(message):
                sources.setdefault(source["url"], source)
    return list(sources.values())


def _user_input(query: str) -> dict[str, Any]:
    return {"messages": [{"role": "user", "content": query}]}


def get_agent_response(query: str) -> dict[str, Any]:
    """Run the agent and return its final answer and the sources it used."""
    response = agent.invoke(_user_input(query), config=RUN_CONFIG)
    messages = response["messages"]

    return {
        "answer": clean_markdown(_message_text(messages[-1])),
        "sources": extract_sources(messages),
    }


def stream_agent_response(query: str) -> Iterator[dict[str, Any]]:
    """Run the agent and yield progress events as they happen.

    Events are dictionaries with a "type" key:
      - "search": the agent started a web search ("query")
      - "token": a piece of the answer being written ("content")
      - "final": the cleaned, complete answer ("answer") and "sources"
    """
    sources: dict[str, dict[str, str]] = {}
    final_text = ""

    for mode, data in agent.stream(
        _user_input(query),
        config=RUN_CONFIG,
        stream_mode=["messages", "updates"],
    ):
        if mode == "messages":
            chunk, _metadata = data
            if isinstance(chunk, AIMessageChunk):
                text = _message_text(chunk)
                if text:
                    yield {"type": "token", "content": text}
            continue

        # "updates": the complete messages each graph step produced.
        for update in data.values():
            for message in (update or {}).get("messages", []):
                if isinstance(message, AIMessage):
                    for tool_call in message.tool_calls:
                        yield {
                            "type": "search",
                            "query": tool_call["args"].get("search_query", ""),
                        }
                    if not message.tool_calls:
                        final_text = _message_text(message)
                elif isinstance(message, ToolMessage):
                    for source in _sources_from_tool_message(message):
                        sources.setdefault(source["url"], source)

    yield {
        "type": "final",
        "answer": clean_markdown(final_text),
        "sources": list(sources.values()),
    }
