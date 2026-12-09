from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="User query for the AI research agent"
    )


class Source(BaseModel):
    title: str
    url: str


class ChatResponse(BaseModel):
    query: str
    answer: str
    sources: list[Source] = Field(
        default_factory=list,
        description="Web search results the agent retrieved while answering"
    )
    status: str
