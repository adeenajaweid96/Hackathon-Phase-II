"""
Message model for chat messages.
Represents individual messages in a conversation (user or assistant).
"""
from sqlmodel import SQLModel, Field, Relationship, Index
from datetime import datetime
from typing import Optional
from enum import Enum
import uuid


class MessageRole(str, Enum):
    """Message role enum."""
    USER = "user"
    ASSISTANT = "assistant"

    def __str__(self):
        return self.value


class Message(SQLModel, table=True):
    """
    Message entity for chat messages.

    Represents a single message in a conversation.
    Can be from user or assistant. Immutable once created.
    """
    __tablename__ = "messages"
    __table_args__ = (
        Index("idx_messages_conversation_id", "conversation_id"),
        Index("idx_messages_conversation_timestamp", "conversation_id", "timestamp"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    conversation_id: uuid.UUID = Field(foreign_key="conversations.id", nullable=False, index=True)
    role: str = Field(nullable=False)
    content: str = Field(min_length=1, max_length=10000, nullable=False)
    timestamp: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships (will be populated when imported together with Conversation)
    # conversation: Optional["Conversation"] = Relationship(back_populates="messages")
