from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CreateSessionRequest(BaseModel):

    title: str = Field(
        default="New Conversation",
        min_length=1,
        max_length=100
    )

    assistant_type: Literal[
        "general",
        "hrms",
        "programming",
        "technical"
    ] = "general"


class SendMessageRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=10000
    )


class ChatMessage(BaseModel):

    role: Literal["user", "model"]

    content: str

    created_at: datetime


class ChatSession(BaseModel):

    session_id: str

    title: str

    assistant_type: str

    created_at: datetime

    updated_at: datetime

    messages: list[ChatMessage] = Field(
        default_factory=list
    )

class UpdateSessionRequest(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=100
    )