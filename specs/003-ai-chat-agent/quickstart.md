# Quickstart Guide: AI Chat Agent

**Feature**: 003-ai-chat-agent
**Date**: 2026-02-09
**Purpose**: Setup and testing instructions for AI-powered chat interface

## Prerequisites

Before implementing the AI Chat Agent feature, ensure you have:

### Required
- ✅ **Existing Todo Web App**: Phase I/II implementation complete (backend + frontend)
- ✅ **Neon PostgreSQL Database**: Active database with users and todos tables
- ✅ **Better Auth JWT System**: Working authentication with JWT token generation
- ✅ **OpenAI API Key**: Valid API key with access to GPT-4 or GPT-3.5-turbo
- ✅ **Python 3.11+**: Backend runtime environment
- ✅ **Node.js 18+**: Frontend runtime environment

### Verify Existing System
```bash
# Backend health check
curl http://localhost:8000/health

# Frontend running
curl http://localhost:3000

# Test authentication (should return JWT token)
curl -X POST http://localhost:8000/api/auth/signin \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test123!@#"}'
```

---

## Phase 1: Database Setup

### Step 1: Create Migration File

Create `backend/alembic/versions/003_add_conversations_and_messages.py`:

```python
"""Add conversations and messages tables for AI chat

Revision ID: 003
Revises: 002
Create Date: 2026-02-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None

def upgrade():
    # Create conversations table
    op.create_table(
        'conversations',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP, nullable=False, server_default=sa.text('CURRENT_TIMESTAMP'))
    )

    # Create indexes for conversations
    op.create_index('idx_conversations_user_id', 'conversations', ['user_id'])
    op.create_index('idx_conversations_user_updated', 'conversations', ['user_id', 'updated_at'])

    # Create messages table
    op.create_table(
        'messages',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('conversation_id', UUID(as_uuid=True), sa.ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('timestamp', sa.TIMESTAMP, nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint("role IN ('user', 'assistant')", name='check_message_role'),
        sa.CheckConstraint("length(content) >= 1 AND length(content) <= 10000", name='check_content_length')
    )

    # Create indexes for messages
    op.create_index('idx_messages_conversation_id', 'messages', ['conversation_id'])
    op.create_index('idx_messages_conversation_timestamp', 'messages', ['conversation_id', 'timestamp'])

    # Create trigger to update conversation.updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_conversation_timestamp()
        RETURNS TRIGGER AS $$
        BEGIN
            UPDATE conversations
            SET updated_at = NEW.timestamp
            WHERE id = NEW.conversation_id;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trigger_update_conversation_timestamp
        AFTER INSERT ON messages
        FOR EACH ROW
        EXECUTE FUNCTION update_conversation_timestamp();
    """)

def downgrade():
    op.execute('DROP TRIGGER IF EXISTS trigger_update_conversation_timestamp ON messages')
    op.execute('DROP FUNCTION IF EXISTS update_conversation_timestamp()')
    op.drop_index('idx_messages_conversation_timestamp', 'messages')
    op.drop_index('idx_messages_conversation_id', 'messages')
    op.drop_table('messages')
    op.drop_index('idx_conversations_user_updated', 'conversations')
    op.drop_index('idx_conversations_user_id', 'conversations')
    op.drop_table('conversations')
```

### Step 2: Run Migration

```bash
cd backend

# Run migration
alembic upgrade head

# Verify tables created
psql $DATABASE_URL -c "\dt"
# Should show: users, todos, conversations, messages

# Verify indexes
psql $DATABASE_URL -c "\di"
# Should show conversation and message indexes
```

### Step 3: Verify Database Schema

```bash
# Check conversations table
psql $DATABASE_URL -c "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='conversations';"

# Check messages table
psql $DATABASE_URL -c "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='messages';"

# Test trigger (insert a message and verify conversation.updated_at changes)
```

---

## Phase 2: Backend Setup

### Step 1: Install Dependencies

Add to `backend/requirements.txt`:
```
openai>=1.10.0
```

Install:
```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables

Add to `backend/.env`:
```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4-turbo-preview  # or gpt-3.5-turbo for lower cost

# Optional: Token limits
MAX_CONVERSATION_TOKENS=6000
MAX_HISTORY_MESSAGES=50
```

### Step 3: Create Backend Models

Files to create (via `/sp.implement`):
- `backend/src/models/conversation.py` - Conversation SQLModel entity
- `backend/src/models/message.py` - Message SQLModel entity

### Step 4: Create Backend Services

Files to create (via `/sp.implement`):
- `backend/src/services/mcp_service.py` - MCP tool implementations
- `backend/src/services/agent_service.py` - OpenAI agent integration
- `backend/src/services/chat_service.py` - Chat orchestration logic

### Step 5: Create Chat API Endpoint

File to create (via `/sp.implement`):
- `backend/src/api/chat.py` - Chat endpoint with JWT auth

Register in `backend/src/main.py`:
```python
# Add after existing router registrations
from src.api.chat import router as chat_router
app.include_router(chat_router)
```

### Step 6: Test Backend

```bash
# Start backend server
cd backend
uvicorn src.main:app --reload --port 8000

# Test chat endpoint (requires valid JWT token)
curl -X POST http://localhost:8000/api/{user_id}/chat \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}'

# Expected response:
# {
#   "conversation_id": "uuid-here",
#   "message": "Hello! I'm here to help you manage your todo list...",
#   "timestamp": "2026-02-09T10:30:00Z"
# }
```

---

## Phase 3: Frontend Setup

### Step 1: Install Dependencies

Add to `frontend/package.json`:
```json
{
  "dependencies": {
    "@chatscope/chat-ui-kit-react": "^2.0.0",
    "@chatscope/chat-ui-kit-styles": "^1.4.0"
  }
}
```

Install:
```bash
cd frontend
npm install
```

### Step 2: Create Chat API Client

File to create (via `/sp.implement`):
- `frontend/lib/api/chat.ts` - Chat API client functions

### Step 3: Create React Query Hook

File to create (via `/sp.implement`):
- `frontend/lib/hooks/useChat.ts` - React Query hook for chat

### Step 4: Create Chat Components

Files to create (via `/sp.implement`):
- `frontend/components/chat/ChatInterface.tsx` - Main chat UI (Client Component)
- `frontend/components/chat/MessageList.tsx` - Message display
- `frontend/components/chat/MessageInput.tsx` - Message input form
- `frontend/components/chat/ConversationList.tsx` - Conversation history sidebar

### Step 5: Create Chat Page

File to create (via `/sp.implement`):
- `frontend/app/chat/page.tsx` - Chat page (Server Component wrapper)

### Step 6: Add Navigation Link

Update `frontend/app/layout.tsx` to add chat navigation:
```tsx
<nav>
  <Link href="/todos">Todos</Link>
  <Link href="/chat">Chat</Link>  {/* Add this */}
</nav>
```

### Step 7: Test Frontend

```bash
# Start frontend dev server
cd frontend
npm run dev

# Open browser
open http://localhost:3000/chat

# Test chat interface:
# 1. Sign in with valid credentials
# 2. Navigate to /chat page
# 3. Send message: "Hello!"
# 4. Verify assistant response appears
# 5. Send todo command: "add buy milk"
# 6. Verify confirmation message
# 7. Send: "show my tasks"
# 8. Verify todo list appears
```

---

## Phase 4: Integration Testing

### Test Scenario 1: New Conversation

```bash
# 1. Sign in and get JWT token
TOKEN=$(curl -X POST http://localhost:8000/api/auth/signin \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test123!@#"}' \
  | jq -r '.access_token')

USER_ID=$(curl -X POST http://localhost:8000/api/auth/signin \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test123!@#"}' \
  | jq -r '.user.id')

# 2. Start new conversation
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}' \
  | jq

# Expected: conversation_id returned, greeting message

# 3. Continue conversation (use conversation_id from step 2)
CONV_ID="uuid-from-step-2"
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"add buy milk\", \"conversation_id\": \"$CONV_ID\"}" \
  | jq

# Expected: Same conversation_id, confirmation message
```

### Test Scenario 2: Todo Operations via Chat

```bash
# Add todo
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"add buy milk\", \"conversation_id\": \"$CONV_ID\"}"

# List todos
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"show my tasks\", \"conversation_id\": \"$CONV_ID\"}"

# Complete todo
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"mark buy milk as done\", \"conversation_id\": \"$CONV_ID\"}"

# Delete todo
curl -X POST http://localhost:8000/api/$USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"delete buy milk\", \"conversation_id\": \"$CONV_ID\"}"
```

### Test Scenario 3: Multi-User Isolation

```bash
# User A creates conversation
USER_A_TOKEN="..."
USER_A_ID="..."
CONV_A=$(curl -X POST http://localhost:8000/api/$USER_A_ID/chat \
  -H "Authorization: Bearer $USER_A_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}' \
  | jq -r '.conversation_id')

# User B tries to access User A's conversation (should fail)
USER_B_TOKEN="..."
USER_B_ID="..."
curl -X POST http://localhost:8000/api/$USER_B_ID/chat \
  -H "Authorization: Bearer $USER_B_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"show history\", \"conversation_id\": \"$CONV_A\"}"

# Expected: 404 Not Found (conversation doesn't belong to User B)
```

---

## Phase 5: Automated Testing

### Backend Tests

Create test files (via `/sp.implement`):
- `backend/tests/test_chat_api.py` - Chat endpoint tests
- `backend/tests/test_agent_service.py` - Agent behavior tests
- `backend/tests/test_mcp_tools.py` - MCP tool tests
- `backend/tests/test_conversation_isolation.py` - Multi-user isolation tests

Run tests:
```bash
cd backend
pytest tests/ -v

# Run specific test file
pytest tests/test_chat_api.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

### Frontend Tests

Create test files (via `/sp.implement`):
- `frontend/__tests__/components/chat/ChatInterface.test.tsx`
- `frontend/__tests__/hooks/useChat.test.ts`

Run tests:
```bash
cd frontend
npm test

# Run with coverage
npm test -- --coverage
```

---

## Troubleshooting

### Issue: OpenAI API Error "Invalid API Key"

**Symptoms**: Chat endpoint returns 500 error, logs show OpenAI authentication failure

**Solution**:
```bash
# Verify API key is set
echo $OPENAI_API_KEY

# Test API key directly
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"

# If invalid, get new key from https://platform.openai.com/api-keys
```

### Issue: Conversation Not Loading

**Symptoms**: Chat endpoint returns 404 for existing conversation_id

**Solution**:
```bash
# Check if conversation exists in database
psql $DATABASE_URL -c "SELECT * FROM conversations WHERE id='your-conversation-id';"

# Check if conversation belongs to user
psql $DATABASE_URL -c "SELECT * FROM conversations WHERE id='your-conversation-id' AND user_id='your-user-id';"

# Verify JWT token user_id matches URL user_id
```

### Issue: Messages Not Persisting

**Symptoms**: Chat works but conversation history is lost on refresh

**Solution**:
```bash
# Check if messages are being inserted
psql $DATABASE_URL -c "SELECT COUNT(*) FROM messages;"

# Check trigger is working
psql $DATABASE_URL -c "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT 5;"

# Verify trigger exists
psql $DATABASE_URL -c "\df update_conversation_timestamp"
```

### Issue: Slow Response Times

**Symptoms**: Chat responses take >5 seconds

**Solution**:
1. Check OpenAI API latency (typically 1-2 seconds)
2. Verify database indexes exist: `\di` in psql
3. Check conversation history size (truncate if >50 messages)
4. Monitor token usage (reduce if approaching limits)

```bash
# Check query performance
psql $DATABASE_URL -c "EXPLAIN ANALYZE SELECT * FROM messages WHERE conversation_id='uuid' ORDER BY timestamp;"
```

### Issue: Cross-User Data Leakage

**Symptoms**: Users can see other users' conversations or todos

**Solution**:
```bash
# Audit all database queries for user_id filtering
grep -r "select.*conversations" backend/src/
grep -r "select.*messages" backend/src/

# Run isolation tests
pytest backend/tests/test_conversation_isolation.py -v

# Check JWT token verification
curl -X POST http://localhost:8000/api/WRONG_USER_ID/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "test"}'

# Expected: 403 Forbidden
```

---

## Performance Benchmarks

Expected performance targets:

| Operation | Target | Measurement |
|-----------|--------|-------------|
| Chat response (with OpenAI) | <3s (p95) | End-to-end API call |
| Conversation history load | <100ms | Database query only |
| Message insert | <50ms | Database insert only |
| MCP tool execution | <300ms | Todo operation only |

Monitor with:
```bash
# Backend logs show timing
tail -f backend/logs/app.log | grep "duration"

# Database query timing
psql $DATABASE_URL -c "SET log_min_duration_statement = 100;"
```

---

## Next Steps

After completing setup and testing:

1. ✅ **Verify all tests pass** (backend + frontend)
2. ✅ **Test multi-user isolation** (no cross-user data access)
3. ✅ **Monitor OpenAI API usage** (track costs and rate limits)
4. ✅ **Review conversation history** (verify persistence and loading)
5. ✅ **Test natural language variations** (different phrasings for same intent)

**Ready for Production Checklist**:
- [ ] All automated tests passing
- [ ] Multi-user isolation verified
- [ ] OpenAI API key secured (not in code)
- [ ] Database indexes created
- [ ] Error handling tested
- [ ] Performance targets met
- [ ] Documentation complete

---

## Additional Resources

- **OpenAI Agents SDK**: https://platform.openai.com/docs/guides/agents
- **ChatKit Documentation**: https://chatscope.io/storybook/react/
- **Neon PostgreSQL**: https://neon.tech/docs
- **FastAPI Testing**: https://fastapi.tiangolo.com/tutorial/testing/
- **React Query**: https://tanstack.com/query/latest/docs/react/overview

**Support**:
- Review spec: `specs/003-ai-chat-agent/spec.md`
- Review plan: `specs/003-ai-chat-agent/plan.md`
- Review research: `specs/003-ai-chat-agent/research.md`
- Review data model: `specs/003-ai-chat-agent/data-model.md`
