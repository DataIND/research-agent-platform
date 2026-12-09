# Research Agent Platform

A research assistant with a Streamlit chat UI, FastAPI backend, LangChain agent,
local Ollama model, and SearXNG web search. Optional LangSmith tracing captures
agent runs in your configured project.

## Architecture

```text
Browser → Streamlit UI → FastAPI → LangChain agent → Ollama
                                      └──────────→ SearXNG
                         LangSmith tracing (optional)
```

The UI sends each prompt to `POST /api/v1/chat`. FastAPI invokes the agent in a
worker thread so model and search calls do not block the async request loop. The
agent can call SearXNG for current information, and LangSmith can capture traced
runs when configured.

## Setup

1. Install Ollama and pull a chat model, for example `ollama pull qwen3:4b`.
2. Copy `.env.example` to `.env` and configure `LANGSMITH_API_KEY` if you want
   tracing. Set `OLLAMA_MODEL`, `SEARXNG_URL`, or `API_BASE_URL` as needed.
3. Install the Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start SearXNG:

   ```bash
   docker compose up -d searxng
   ```

5. Start the FastAPI backend in one terminal:

   ```bash
   uvicorn app.main:app --reload
   ```

6. Start the Streamlit UI in another terminal:

   ```bash
   streamlit run streamlit_app.py
   ```

Open the local URL printed by Streamlit (usually `http://localhost:8501`). The
sidebar shows whether the UI can reach FastAPI and lets you change its address.
The backend exposes:

- `POST /api/v1/chat`: returns the full answer and its `sources` in one response.
- `POST /api/v1/chat/stream`: streams newline-delimited JSON events (`search`,
  `token`, `final`, `error`) as the agent works. The Streamlit UI uses this one.
- `GET /health`.

## LangSmith

Set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` in
`.env` to trace requests. Existing configurations using
`LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY`, and `LANGCHAIN_PROJECT` are also
supported.
