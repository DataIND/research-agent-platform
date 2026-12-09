"""Streamlit chat UI for the FastAPI research agent."""

import os

import requests
import streamlit as st
from dotenv import load_dotenv


load_dotenv()

st.set_page_config(
    page_title="Fieldnotes · AI Research",
    page_icon="⌕",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap');
      :root { --ink: #20251f; --muted: #777c72; --paper: #f7f7f2; --green: #456b4e; }
      .stApp { background: var(--paper); color: var(--ink); }
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      [data-testid="stHeader"] { background: transparent; }
      .block-container { max-width: 850px; padding-top: 2.5rem; padding-bottom: 4rem; }
      .eyebrow { color: var(--green); font: 500 0.72rem 'DM Mono', monospace; letter-spacing: .14em; text-transform: uppercase; }
      .hero-title { font: 600 clamp(2.6rem, 6vw, 4rem)/1.02 'Newsreader', serif; letter-spacing: -.045em; margin: .6rem 0 .75rem; color: var(--ink); }
      .hero-copy { color: var(--muted); font-size: 1rem; line-height: 1.65; max-width: 570px; }
      .rule { height: 1px; background: #dedfd6; margin: 1.7rem 0 1.4rem; }
      [data-testid="stChatMessage"] { border: 1px solid #e7e8df; border-radius: 16px; padding: 1rem 1.1rem; background: rgba(255,255,255,.62); }
      [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] { line-height: 1.72; }
      [data-testid="stChatInput"] { border-color: #d7d9cf; border-radius: 14px; }
      [data-testid="stChatInput"] textarea { font-family: 'DM Sans', sans-serif; }
      section[data-testid="stSidebar"] { background: #eff0e9; border-right: 1px solid #e1e3d9; }
      section[data-testid="stSidebar"] h2 { font: 600 1.35rem 'Newsreader', serif; }
      .sidebar-note { color: #74796f; font-size: .88rem; line-height: 1.6; }
      .status-pill { display: inline-flex; align-items: center; gap: .45rem; padding: .42rem .7rem; border-radius: 99px; background: #e4eee3; color: #385c3e; font: 500 .75rem 'DM Mono', monospace; }
      .status-offline { background: #f5e8df; color: #93583d; }
      .stButton button { border-radius: 10px; }
      @media (max-width: 640px) { .block-container { padding-top: 1.5rem; } }
    </style>
    """,
    unsafe_allow_html=True,
)


if "messages" not in st.session_state:
    st.session_state.messages = []
if "suggested_query" not in st.session_state:
    st.session_state.suggested_query = None


st.sidebar.markdown("## Research desk")
st.sidebar.markdown(
    '<p class="sidebar-note">A local research assistant powered by LangChain, '
    "Ollama, and SearXNG. Answers can include source links from web search.</p>",
    unsafe_allow_html=True,
)
default_api_url = os.getenv("API_BASE_URL", "http://localhost:8000")
api_url = st.sidebar.text_input(
    "FastAPI address",
    value=default_api_url,
    help="The address where the FastAPI service is running.",
).strip().rstrip("/")

try:
    health = requests.get(f"{api_url}/health", timeout=2)
    is_online = health.ok
except requests.RequestException:
    is_online = False

if is_online:
    st.sidebar.markdown(
        '<span class="status-pill">● API CONNECTED</span>',
        unsafe_allow_html=True,
    )
else:
    st.sidebar.markdown(
        '<span class="status-pill status-offline">● API OFFLINE</span>',
        unsafe_allow_html=True,
    )
    st.sidebar.caption("Start the API with `uvicorn app.main:app --reload`.")

st.sidebar.markdown('<div class="rule"></div>', unsafe_allow_html=True)
st.sidebar.markdown("### How it works")
st.sidebar.markdown(
    '<p class="sidebar-note">Your question is sent to the FastAPI agent. '
    "The agent uses your local Ollama model and searches through SearXNG when needed. "
    "Each prompt is processed as a standalone request.</p>",
    unsafe_allow_html=True,
)
if st.sidebar.button("Clear conversation", use_container_width=True):
    st.session_state.messages = []
    st.rerun()


st.markdown('<div class="eyebrow">Local AI · Research assistant</div>', unsafe_allow_html=True)
st.markdown('<h1 class="hero-title">Find the signal.</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-copy">Ask a question, explore current information, and get a clear answer '
    "with source links when available.</p>",
    unsafe_allow_html=True,
)
st.markdown('<div class="rule"></div>', unsafe_allow_html=True)

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if not st.session_state.messages:
    st.markdown("**Start with a question like**")
    suggestions = [
        "What are the latest developments in renewable energy?",
        "Compare the leading open source language models",
        "Explain a recent scientific discovery in simple terms",
    ]
    columns = st.columns(len(suggestions))
    for column, suggestion in zip(columns, suggestions):
        with column:
            if st.button(suggestion, use_container_width=True, key=suggestion):
                st.session_state.suggested_query = suggestion
                st.rerun()

query = st.chat_input("Ask your research question…")
if st.session_state.suggested_query:
    query = st.session_state.suggested_query
    st.session_state.suggested_query = None

if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Researching your question…"):
            try:
                response = requests.post(
                    f"{api_url}/api/v1/chat",
                    json={"query": query},
                    timeout=(5, 300),
                )
                response.raise_for_status()
                answer = response.json().get("answer", "The API returned no answer.")
            except requests.Timeout:
                answer = "The request took too long. Please try again."
            except requests.ConnectionError:
                answer = "Could not connect to the API. Check the FastAPI address in the sidebar."
            except requests.HTTPError as error:
                try:
                    detail = error.response.json().get("detail", str(error))
                except (ValueError, AttributeError):
                    detail = str(error)
                answer = f"The research request failed: {detail}"
            except (requests.RequestException, ValueError) as error:
                answer = f"Could not read the API response: {error}"

        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
