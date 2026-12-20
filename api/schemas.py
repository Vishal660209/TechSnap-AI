
from pydantic import BaseModel, Field


class AskRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=10
    )

    min_similarity: float = Field(
        default=0.20,
        ge=0.0,
        le=1.0
    )


class SourceResponse(BaseModel):

    source_number: int
    file: str
    page: int | None = None
    chunk_id: int
    similarity: float


class AskResponse(BaseModel):

    answer: str
    answer_origin: str = "unknown"
    sources: list[SourceResponse]
    response_time_ms: float
    confidence: float = 0.0
    grounded: bool = False

class ConversationCreateRequest(BaseModel):
    """Optional first message and known failed steps for a new support case."""

    message: str | None = Field(default=None, max_length=2000)
    user_id: str | None = Field(default=None, max_length=200)
    tried_steps: list[str] = Field(default_factory=list, max_length=25)


class SupportMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    tried_steps: list[str] = Field(default_factory=list, max_length=25)


class EscalationRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class ResolveConversationRequest(BaseModel):
    resolution_note: str | None = Field(default=None, max_length=1000)
