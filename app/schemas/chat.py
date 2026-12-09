
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="User query for the AI research agent"
    )


class ChatResponse(BaseModel):
    query: str
    answer: str
    status: str
