"""
Conversation model for AI chat sessions.
Represents a chat session between a user and the AI agent.
"""
from sqlmodel import SQLModel, Field, Relationship, Index
from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional, List
import uuid


class Conversation(SQLModel, table=True):
    """
    Conversation entity for chat sessions.

    Represents a chat session between a user and the AI agent.
    Contains multiple messages and belongs to exactly one user.
    """
    __tablename__ = "conversations"
    __table_args__ = (
        Index("idx_conversations_user_id", "user_id"),
        Index("idx_conversations_user_updated", "user_id", "updated_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", nullable=False, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships (will be populated when Message model is imported)
    # messages: List["Message"] = Relationship(back_populates="conversation", cascade_delete=True)


# Pydantic Request/Response Models

class ConversationResponse(BaseModel):
    """Response model for conversation metadata."""
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConversationListItem(BaseModel):
    """Response model for conversation list item with preview."""
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    message_count: int
    last_message_preview: Optional[str] = None
    last_message_timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    """Response model for paginated conversation list."""
    conversations: List[ConversationListItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class MessageResponse(BaseModel):
    """Response model for a single message."""
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    timestamp: datetime

    class Config:
        from_attributes = True


class ConversationDetailResponse(BaseModel):
    """Response model for conversation with all messages."""
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse]

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """Request model for sending chat messages."""
    message: str = Field(min_length=1, max_length=10000)
    conversation_id: Optional[uuid.UUID] = None

    @field_validator('message')
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        """Validate message is not empty or whitespace only."""
        if not v.strip():
            raise ValueError('Message cannot be empty or whitespace only')
        return v.strip()


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    conversation_id: uuid.UUID
    message: str
    timestamp: datetime

