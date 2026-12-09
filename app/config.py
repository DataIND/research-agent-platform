"""Load application environment and normalize LangSmith settings."""

import os

from dotenv import load_dotenv


load_dotenv()

# LangSmith's current variable names are preferred. Preserve compatibility with
# projects that still use the former LANGCHAIN_* tracing variables.
_LEGACY_SETTINGS = {
    "LANGSMITH_TRACING": "LANGCHAIN_TRACING_V2",
    "LANGSMITH_API_KEY": "LANGCHAIN_API_KEY",
    "LANGSMITH_PROJECT": "LANGCHAIN_PROJECT",
}

for setting, legacy_setting in _LEGACY_SETTINGS.items():
    if not os.getenv(setting) and os.getenv(legacy_setting):
        os.environ[setting] = os.environ[legacy_setting]
