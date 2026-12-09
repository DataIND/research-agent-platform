# Research Agent Platform

A research assistant with a Streamlit chat UI, FastAPI backend, LangChain agent,
local Ollama model, and SearXNG web search. Optional LangSmith tracing captures
agent runs in your configured project.
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A self-hosted AI research assistant. Ask a question in the chat UI, and a
LangChain agent running on a local Ollama model searches the web through your
own SearXNG instance, then writes a sourced answer that streams back as it is
generated. Your model and searches stay on your machine. LangSmith tracing is
available but off by default.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Project structure](#project-structure)
- [Tracing with LangSmith](#tracing-with-langsmith)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [License](#license)

## Features

- **Local inference.** Answers come from a model you run with Ollama.
- **Private web search.** The agent searches through a self-hosted SearXNG
  instance instead of a third-party search API.
- **Streaming answers.** The chat UI shows each search as it happens and the
  answer as it is written.
- **Sources with every answer.** The search results the agent used are listed
  under each reply.
- **REST API.** A FastAPI backend with a standard and a streaming chat endpoint,
  usable without the UI.
- **Optional tracing.** Agent runs can be traced in LangSmith.

## Architecture

```text
Browser → Streamlit UI → FastAPI → LangChain agent → Ollama
                                      └──────────→ SearXNG
                         LangSmith tracing (optional)
```mermaid
flowchart LR
    User([Browser]) --> UI[Streamlit UI]
    UI -->|POST /api/v1/chat/stream| API[FastAPI backend]
    API --> Agent[LangChain agent]
    Agent -->|chat + tool calls| Ollama[(Ollama model)]
    Agent -->|search tool| SearXNG[(SearXNG)]
    Agent -.->|optional traces| LangSmith[(LangSmith)]
```

1. The Streamlit UI sends the question to the FastAPI backend.
2. The LangChain agent decides whether it needs current information. If it
   does, it calls the search tool, which queries SearXNG and returns the top
   five results.
3. The model writes an answer from those results, citing their URLs.
4. The backend streams progress events back to the UI: each search, the answer
   text as it is generated, and finally the cleaned answer with its sources.

Model and search calls run outside the async event loop, so one slow request
does not block others.

## Prerequisites

- [Python](https://www.python.org/downloads/) 3.11 or later
- [Ollama](https://ollama.com/download), running locally
- [Docker](https://docs.docker.com/get-docker/) with Docker Compose, to run
  SearXNG
- An Ollama model that supports **tool calling**, such as `qwen3:4b` (the
  default) or `llama3.1:8b`. Models without tool support cannot search.

## Quick start

**1. Clone the repository**

```bash
git clone https://github.com/DataIND/research-agent-platform.git
cd research-agent-platform
```

**2. Pull a model**

```bash
ollama pull qwen3:4b
```

**3. Create a virtual environment and install dependencies**

```bash
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS or Linux, or
`.venv\Scripts\activate` on Windows. Then:

```bash
pip install -r requirements.txt
```

**4. Configure the environment**

```bash
cp .env.example .env
```

The defaults work for a local setup. See [Configuration](#configuration) for
the available settings.

**5. Set a SearXNG secret key**

Replace `secret_key` in `searxng/settings.yml` with a random value, for example
the output of:

```bash
openssl rand -hex 32
```

**6. Start SearXNG**

```bash
docker compose up -d
```

**7. Start the backend**

```bash
uvicorn app.main:app --reload
```

**8. Start the UI** (in a second terminal, with the virtual environment active)

```bash
streamlit run streamlit_app.py
```

Open http://localhost:8501. The sidebar shows whether the UI can reach the
backend, and lets you change the backend's address.

To stop SearXNG when you are done:

```bash
docker compose down
```

The UI sends each prompt to `POST /api/v1/chat`. FastAPI invokes the agent in a
worker thread so model and search calls do not block the async request loop. The
agent can call SearXNG for current information, and LangSmith can capture traced
runs when configured.
### Default ports

## Setup
| Service | Port | URL |
| --- | --- | --- |
| Streamlit UI | 8501 | http://localhost:8501 |
| FastAPI backend | 8000 | http://localhost:8000 |
| SearXNG | 8080 | http://localhost:8080 |

1. Install Ollama and pull a chat model, for example `ollama pull qwen3:4b`.
2. Copy `.env.example` to `.env` and configure `LANGSMITH_API_KEY` if you want
   tracing. Set `OLLAMA_MODEL`, `SEARXNG_URL`, or `API_BASE_URL` as needed.
3. Install the Python dependencies:
## Configuration

   ```bash
   pip install -r requirements.txt
   ```
Settings are read from environment variables, or from a `.env` file in the
project root.

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3:4b` | Ollama model the agent uses. Must support tool calling. |
| `SEARXNG_URL` | `http://localhost:8080` | Address of the SearXNG instance. |
| `API_BASE_URL` | `http://localhost:8000` | Backend address used by the Streamlit UI. |
| `LANGSMITH_TRACING` | `false` | Set to `true` to send traces to LangSmith. |
| `LANGSMITH_API_KEY` | | LangSmith API key. Required when tracing is on. |
| `LANGSMITH_PROJECT` | `local-ai-research-agent` | LangSmith project that receives traces. |

## API reference

Interactive documentation is served at http://localhost:8000/docs while the
backend is running.

### `POST /api/v1/chat`

Runs the agent and returns the complete answer.

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the latest developments in solid-state batteries?"}'
```

```json
{
  "query": "What are the latest developments in solid-state batteries?",
  "answer": "**Solid-state batteries** ...",
  "sources": [
    { "title": "Example article", "url": "https://example.com/article" }
  ],
  "status": "success"
}
```

4. Start SearXNG:
`query` must be between 1 and 5,000 characters.

   ```bash
   docker compose up -d searxng
   ```
### `POST /api/v1/chat/stream`

Takes the same request body and streams the agent's progress as
newline-delimited JSON (`application/x-ndjson`), one event per line:

| Event | Fields | Meaning |
| --- | --- | --- |
| `search` | `query` | The agent started a web search. |
| `token` | `content` | A piece of the answer as it is generated. |
| `final` | `answer`, `sources` | The complete, cleaned answer and its sources. |
| `error` | `message` | The run failed. No further events follow. |

```bash
curl -N -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"query": "What is new in Python this year?"}'
```

### `GET /health`

Returns `{"status": "healthy", ...}` when the backend is running. It does not
check Ollama or SearXNG.

### Errors

| Status | Cause |
| --- | --- |
| `422` | The request body is invalid, for example an empty `query`. |
| `502` | Ollama returned an error, such as a model that has not been pulled. |
| `503` | The backend could not reach Ollama. |
| `500` | Any other agent failure. Details are written to the backend log. |

On the streaming endpoint, failures arrive as an `error` event instead.

## Project structure

```text
research-agent-platform/
├── app/
│   ├── agents/research_agent.py  # Agent, model setup, streaming and source extraction
│   ├── api/routes/chat.py        # Chat endpoints and error handling
│   ├── schemas/chat.py           # Request and response models
│   ├── tools/search.py           # SearXNG search tool
│   ├── config.py                 # Environment loading and LangSmith settings
│   └── main.py                   # FastAPI application
├── searxng/settings.yml          # SearXNG configuration (JSON output enabled)
├── .streamlit/config.toml        # UI theme
├── streamlit_app.py              # Streamlit chat UI
├── docker-compose.yml            # SearXNG service
├── requirements.txt
└── .env.example
```

## Tracing with LangSmith

To record agent runs, including each model call and search, set these in
`.env`:

```dotenv
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-api-key
LANGSMITH_PROJECT=local-ai-research-agent
```

5. Start the FastAPI backend in one terminal:
Get an API key from [smith.langchain.com](https://smith.langchain.com/). The
older `LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY` and `LANGCHAIN_PROJECT`
variables are also supported.

   ```bash
   uvicorn app.main:app --reload
   ```
## Troubleshooting

6. Start the Streamlit UI in another terminal:
| Symptom | Likely cause and fix |
| --- | --- |
| Sidebar shows **API OFFLINE** | The backend is not running, or the address in the sidebar is wrong. Start it with `uvicorn app.main:app --reload`. |
| "Could not reach the Ollama server" | Ollama is not running. Start the Ollama app or run `ollama serve`. |
| "Ollama returned an error: model ... not found" | Pull the model set in `OLLAMA_MODEL`, for example `ollama pull qwen3:4b`. |
| Answers never cite sources or search | The model may not support tool calling. Switch to a model that does. |
| "Search service error" in answers | SearXNG is not reachable. Check `docker compose ps` and `SEARXNG_URL`. |
| A port is already in use | Change the port mapping in `docker-compose.yml`, start uvicorn with `--port`, or start Streamlit with `--server.port`. |

   ```bash
   streamlit run streamlit_app.py
   ```
## Limitations

Open the local URL printed by Streamlit (usually `http://localhost:8501`). The
sidebar shows whether the UI can reach FastAPI and lets you change its address.
The backend exposes `POST /api/v1/chat` and `GET /health`.
- Each question is answered independently. The agent does not see earlier
  messages in the conversation.
- The search tool passes only the top five SearXNG results to the model.
- Answer quality depends on the local model. Small models can misread or
  misattribute search results, so check important claims against the sources.

## LangSmith
## License

Set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` in
`.env` to trace requests. Existing configurations using
`LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY`, and `LANGCHAIN_PROJECT` are also
supported.
Released under the [MIT License](LICENSE).
