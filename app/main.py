import logging

from fastapi import FastAPI

from app.api.routes.chat import router as chat_router


# Show the app's own INFO logs (such as search queries) next to uvicorn's.
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Local AI Research Agent",
    description="LangChain + Ollama + SearXNG",
    version="1.0.0"
)


app.include_router(chat_router)


@app.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "service": "Local AI Research Agent"
    }
