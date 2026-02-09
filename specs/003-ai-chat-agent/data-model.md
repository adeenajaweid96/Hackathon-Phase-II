# Data Model: AI Chat Agent

**Feature**: 003-ai-chat-agent
**Date**: 2026-02-09
**Purpose**: Define database entities for conversation and message persistence

## Overview

The AI Chat Agent feature introduces two new entities to support stateless conversation management:
1. **Conversation**: Represents a chat session between a user and the AI agent
2. **Message**: Represents individual messages within a conversation (user or assistant)

These entities integrate with existing User and Todo entities to provide multi-user chat functionality with strict data isolation.

---

## Entity: Conversation

### Purpose
Represents a chat session between a user and the AI agent. Each conversation belongs to exactly one user and contains multiple messages. Conversations persist indefinitely to allow users to review past interactions.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary Key, NOT NULL | Unique conversation identifier |
| `user_id` | UUID | Foreign Key → users.id, NOT NULL, Indexed | Owner of the conversation |
| `created_at` | TIMESTAMP | NOT NULL, Default: CURRENT_TIMESTAMP | When conversation was created |
| `updated_at` | TIMESTAMP | NOT NULL, Default: CURRENT_TIMESTAMP | Last message timestamp (updated on each new message) |

### Relationships

- **Belongs to User**: `user_id` → `users.id` (Many-to-One)
  - Each conversation belongs to exactly one user
  - User can have multiple conversations
  - Cascade delete: Deleting user deletes all their conversations

- **Has many Messages**: `id` ← `messages.conversation_id` (One-to-Many)
  - Each conversation contains zero or more messages
  - Messages are ordered chronologically by timestamp
  - Cascade delete: Deleting conversation deletes all its messages

### Validation Rules

1. **User ID Required**: `user_id` must reference an existing user in the `users` table
2. **Timestamps**: `created_at` and `updated_at` must be valid UTC timestamps
3. **Updated At**: `updated_at` must be >= `created_at`
4. **Immutable Creation**: `created_at` cannot be modified after creation
5. **Auto Update**: `updated_at` automatically updated when new messages are added

### Indexes

```sql
-- Primary key index (automatic)
PRIMARY KEY (id)

-- User filtering index (for listing user's conversations)
CREATE INDEX idx_conversations_user_id ON conversations(user_id);

-- User + updated_at index (for sorting conversations by recency)
CREATE INDEX idx_conversations_user_updated ON conversations(user_id, updated_at DESC);
```

### State Transitions

Conversations have no explicit state field. State is implicit:
- **Active**: Has messages, `updated_at` is recent
- **Inactive**: No recent messages (can be resumed at any time)
- **Empty**: No messages yet (newly created)

### SQLModel Definition

```python
from sqlmodel import SQLModel, Field, Relationship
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

    # Relationships
    messages: List["Message"] = Relationship(back_populates="conversation", cascade_delete=True)
```

---

## Entity: Message

### Purpose
Represents a single message in a conversation. Messages can be from the user or the AI assistant. Messages are immutable once created and ordered chronologically within a conversation.

### Fields

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | Primary Key, NOT NULL | Unique message identifier |
| `conversation_id` | UUID | Foreign Key → conversations.id, NOT NULL, Indexed | Parent conversation |
| `role` | ENUM | NOT NULL, Values: 'user', 'assistant' | Message sender (user or AI) |
| `content` | TEXT | NOT NULL, Min: 1 char, Max: 10,000 chars | Message content |
| `timestamp` | TIMESTAMP | NOT NULL, Default: CURRENT_TIMESTAMP | When message was created |

### Relationships

- **Belongs to Conversation**: `conversation_id` → `conversations.id` (Many-to-One)
  - Each message belongs to exactly one conversation
  - Conversation can have multiple messages
  - Cascade delete: Deleting conversation deletes all its messages

### Validation Rules

1. **Conversation ID Required**: `conversation_id` must reference an existing conversation
2. **Role Validation**: `role` must be either 'user' or 'assistant'
3. **Content Required**: `content` must not be empty (min 1 character)
4. **Content Length**: `content` must not exceed 10,000 characters
5. **Timestamp Required**: `timestamp` must be a valid UTC timestamp
6. **Immutability**: Messages cannot be edited or deleted individually (only via conversation cascade)

### Indexes

```sql
-- Primary key index (automatic)
PRIMARY KEY (id)

-- Conversation filtering index (for loading conversation history)
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);

-- Conversation + timestamp index (for chronological ordering)
CREATE INDEX idx_messages_conversation_timestamp ON messages(conversation_id, timestamp ASC);
```

### State Transitions

Messages are immutable - no state transitions. Once created, messages cannot be modified or deleted (except via conversation cascade delete).

### SQLModel Definition

```python
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional
from enum import Enum
import uuid

class MessageRole(str, Enum):
    """Message role enum."""
    USER = "user"
    ASSISTANT = "assistant"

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
    role: MessageRole = Field(nullable=False)
    content: str = Field(min_length=1, max_length=10000, nullable=False)
    timestamp: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    conversation: Optional[Conversation] = Relationship(back_populates="messages")
```

---

## Pydantic Request/Response Models

### ConversationResponse

```python
from pydantic import BaseModel
from datetime import datetime
import uuid

class ConversationResponse(BaseModel):
    """Response model for conversation metadata."""
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    message_count: int  # Computed field

    class Config:
        from_attributes = True
```

### MessageResponse

```python
class MessageResponse(BaseModel):
    """Response model for individual messages."""
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime

    class Config:
        from_attributes = True
```

### ChatRequest

```python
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
```

### ChatResponse

```python
class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    conversation_id: uuid.UUID
    message: str
    timestamp: datetime
```

---

## Database Migration

### Migration File: `003_add_conversations_and_messages.sql`

```sql
-- Create conversations table
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for conversations
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_conversations_user_updated ON conversations(user_id, updated_at DESC);

-- Create messages table
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL CHECK (length(content) >= 1 AND length(content) <= 10000),
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for messages
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_conversation_timestamp ON messages(conversation_id, timestamp ASC);

-- Add trigger to update conversation.updated_at when messages are added
CREATE OR REPLACE FUNCTION update_conversation_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE conversations
    SET updated_at = NEW.timestamp
    WHERE id = NEW.conversation_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_conversation_timestamp
AFTER INSERT ON messages
FOR EACH ROW
EXECUTE FUNCTION update_conversation_timestamp();
```

---

## Entity Relationships Diagram

```
┌─────────────────┐
│     User        │
│  (existing)     │
│─────────────────│
│ id (PK)         │
│ email           │
│ password_hash   │
└────────┬────────┘
         │
         │ 1:N
         │
┌────────▼────────┐
│  Conversation   │
│─────────────────│
│ id (PK)         │
│ user_id (FK)    │◄─── Filters by authenticated user_id
│ created_at      │
│ updated_at      │
└────────┬────────┘
         │
         │ 1:N
         │
┌────────▼────────┐
│    Message      │
│─────────────────│
│ id (PK)         │
│ conversation_id │
│ role            │
│ content         │
│ timestamp       │
└─────────────────┘
```

---

## Data Isolation Strategy

### User-Level Isolation

All conversation queries MUST filter by authenticated `user_id`:

```python
# ✅ CORRECT: Filter by user_id
conversations = await session.execute(
    select(Conversation)
    .where(Conversation.user_id == authenticated_user_id)
    .order_by(Conversation.updated_at.desc())
)

# ❌ INCORRECT: No user_id filter (security vulnerability)
conversations = await session.execute(
    select(Conversation)
    .order_by(Conversation.updated_at.desc())
)
```

### Conversation-Level Isolation

When loading messages, verify conversation ownership:

```python
# ✅ CORRECT: Verify conversation belongs to user
conversation = await session.execute(
    select(Conversation)
    .where(
        Conversation.id == conversation_id,
        Conversation.user_id == authenticated_user_id
    )
)

if not conversation:
    raise HTTPException(status_code=404, detail="Conversation not found")

# Then load messages
messages = await session.execute(
    select(Message)
    .where(Message.conversation_id == conversation_id)
    .order_by(Message.timestamp.asc())
)
```

---

## Performance Considerations

### Query Optimization

1. **Conversation List**: Use `idx_conversations_user_updated` for fast user filtering and sorting
2. **Message History**: Use `idx_messages_conversation_timestamp` for fast chronological loading
3. **Connection Pooling**: Neon provides automatic connection pooling
4. **Batch Operations**: Insert user and assistant messages in single transaction

### Expected Performance

- **Conversation List Query**: <50ms for 100 conversations
- **Message History Query**: <100ms for 100 messages
- **Message Insert**: <50ms per message
- **Conversation Create**: <30ms

### Monitoring

Track these metrics:
- Average query execution time per operation
- 95th percentile latency
- Database connection pool utilization
- Message count per conversation (for truncation decisions)

---

## Summary

Two new entities support stateless AI chat:
1. **Conversation**: Chat session with user ownership and timestamps
2. **Message**: Individual messages with role, content, and chronological ordering

**Key Design Decisions**:
- UUID primary keys for distributed system compatibility
- Cascade deletes for data cleanup
- Immutable messages for audit trail
- Indexed queries for performance
- User-level data isolation for security
- Trigger-based timestamp updates for consistency
