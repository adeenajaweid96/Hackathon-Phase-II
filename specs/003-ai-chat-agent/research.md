# Research Findings: AI Chat Agent Implementation

**Feature**: 003-ai-chat-agent
**Date**: 2026-02-09
**Purpose**: Resolve technical unknowns before task generation

## R1: OpenAI Agents SDK Integration Patterns

### Decision
Use OpenAI Agents SDK with per-request agent initialization and conversation history injection via messages array.

### Rationale
- **Stateless Architecture**: Per-request initialization ensures no state leakage between users
- **Conversation Context**: OpenAI API accepts messages array with role/content pairs for history
- **Error Handling**: SDK provides structured error responses that can be translated to user-friendly messages
- **Token Management**: SDK handles token counting and provides warnings when approaching limits

### Alternatives Considered
1. **Singleton Agent Instance**: Rejected - violates stateless architecture principle, risks state contamination
2. **LangChain**: Rejected - not in approved technology stack (Principle VI)
3. **Custom Agent Implementation**: Rejected - reinventing the wheel, OpenAI Agents SDK is battle-tested

### Implementation Guidance

**Agent Initialization Pattern**:
```python
# Per-request initialization (stateless)
from openai import OpenAI

def create_agent(api_key: str, tools: list):
    client = OpenAI(api_key=api_key)
    return client.beta.assistants.create(
        model="gpt-4-turbo-preview",
        instructions="System prompt here...",
        tools=tools
    )
```

**Conversation History Format**:
```python
messages = [
    {"role": "user", "content": "add buy milk"},
    {"role": "assistant", "content": "I've added 'buy milk' to your list"},
    {"role": "user", "content": "show my tasks"}
]
```

**Error Handling Pattern**:
```python
try:
    response = client.chat.completions.create(...)
except openai.APIError as e:
    # Translate to user-friendly message
    return "I'm having trouble processing your request right now."
except openai.RateLimitError as e:
    return "Too many requests. Please try again in a moment."
```

**Token Management Strategy**:
- Monitor token usage per request using `response.usage.total_tokens`
- Implement conversation history truncation when approaching model limits (8k tokens for GPT-4)
- Keep most recent 50 messages, summarize older messages if needed
- Log token usage for monitoring and optimization

---

## R2: Model Context Protocol (MCP) Implementation

### Decision
Implement MCP tools as Python functions with JSON schema definitions, registered with OpenAI agent as function calling tools.

### Rationale
- **OpenAI Compatibility**: OpenAI function calling API is the standard for tool integration
- **Type Safety**: JSON schema provides input validation and type checking
- **Stateless Design**: Functions receive all required context (user_id) as parameters
- **Error Propagation**: Function return values include success/error status for agent interpretation

### Alternatives Considered
1. **Custom MCP Server**: Rejected - unnecessary complexity for Phase III, direct function calls sufficient
2. **REST API Tools**: Rejected - adds network latency, function calls are faster
3. **Database Triggers**: Rejected - violates separation of concerns, harder to test

### Implementation Guidance

**MCP Tool Definition Pattern**:
```python
# Tool function with JSON schema
def add_todo_tool(title: str, description: str = None, user_id: str = None):
    """
    Add a new todo for the user.

    Args:
        title: Todo title (required)
        description: Todo description (optional)
        user_id: User ID from agent context (required)

    Returns:
        dict: {"success": bool, "todo": dict | None, "error": str | None}
    """
    try:
        # Database operation with user_id filtering
        todo = await TodoService.create_todo(session, TodoCreate(
            title=title,
            description=description
        ), user_id)

        return {
            "success": True,
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "description": todo.description,
                "created_at": todo.created_at.isoformat()
            },
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "todo": None,
            "error": "Failed to create todo. Please try again."
        }

# JSON Schema for OpenAI function calling
add_todo_schema = {
    "type": "function",
    "function": {
        "name": "add_todo",
        "description": "Create a new todo item for the user",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The todo title"
                },
                "description": {
                    "type": "string",
                    "description": "Optional todo description"
                }
            },
            "required": ["title"]
        }
    }
}
```

**Tool Registration Pattern**:
```python
tools = [
    add_todo_schema,
    list_todos_schema,
    update_todo_schema,
    complete_todo_schema,
    delete_todo_schema
]

# Register with OpenAI agent
response = client.chat.completions.create(
    model="gpt-4-turbo-preview",
    messages=messages,
    tools=tools,
    tool_choice="auto"  # Let agent decide when to use tools
)
```

**User Context Injection**:
- User ID must be injected into tool calls by the agent service
- Tools should not accept user_id from agent (security risk)
- Agent service wraps tool calls with authenticated user_id

---

## R3: ChatKit Integration with Next.js App Router

### Decision
Use ChatKit components in Client Components with Server Component wrapper for initial data loading. Implement polling for message updates (no WebSocket in Phase III).

### Rationale
- **App Router Compatibility**: ChatKit components require client-side interactivity (useState, event handlers)
- **Performance**: Server Components for initial page load, Client Components for chat UI
- **Simplicity**: Polling is simpler than WebSocket for Phase III, sufficient for MVP
- **React Query Integration**: React Query handles polling, caching, and optimistic updates

### Alternatives Considered
1. **Full Client-Side Rendering**: Rejected - loses Next.js SSR benefits, slower initial load
2. **WebSocket Real-Time Updates**: Rejected - out of scope for Phase III, adds complexity
3. **Server Actions**: Rejected - not suitable for chat (need immediate feedback, not form submission)

### Implementation Guidance

**Component Architecture**:
```typescript
// app/chat/page.tsx (Server Component)
export default function ChatPage() {
  return <ChatInterface />;
}

// components/chat/ChatInterface.tsx (Client Component)
'use client';

import { useState } from 'react';
import { useChat } from '@/lib/hooks/useChat';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';

export function ChatInterface() {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const { messages, sendMessage, isLoading } = useChat(conversationId);

  return (
    <div className="flex flex-col h-screen">
      <MessageList messages={messages} />
      <MessageInput onSend={sendMessage} isLoading={isLoading} />
    </div>
  );
}
```

**React Query Hook Pattern**:
```typescript
// lib/hooks/useChat.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { chatApi } from '@/lib/api/chat';

export function useChat(conversationId: string | null) {
  const queryClient = useQueryClient();

  // Poll for new messages every 3 seconds
  const { data: messages } = useQuery({
    queryKey: ['messages', conversationId],
    queryFn: () => chatApi.getMessages(conversationId),
    refetchInterval: 3000,
    enabled: !!conversationId
  });

  // Send message mutation
  const sendMessageMutation = useMutation({
    mutationFn: (message: string) => chatApi.sendMessage(message, conversationId),
    onSuccess: (data) => {
      // Update conversation ID if new conversation
      if (!conversationId) {
        setConversationId(data.conversation_id);
      }
      // Invalidate messages query to refetch
      queryClient.invalidateQueries(['messages', data.conversation_id]);
    }
  });

  return {
    messages: messages || [],
    sendMessage: sendMessageMutation.mutate,
    isLoading: sendMessageMutation.isPending
  };
}
```

**Polling Strategy**:
- Poll every 3 seconds when conversation is active
- Stop polling when user navigates away (React Query cleanup)
- Use optimistic updates for sent messages (show immediately, confirm on response)

---

## R4: Conversation History Management

### Decision
Load full conversation history on each request with database query optimization via indexes. Implement token-based truncation (keep recent 50 messages) when approaching model limits.

### Rationale
- **Simplicity**: Full history loading is straightforward, no pagination complexity
- **Performance**: Proper indexes make full history queries fast (<100ms for 100 messages)
- **Context Quality**: Agent has complete conversation context for better responses
- **Token Management**: Truncation only when necessary, preserves context quality

### Alternatives Considered
1. **Pagination**: Rejected - adds complexity, agent needs full context for coherent responses
2. **Message Summarization**: Rejected - out of scope for Phase III, can add later if needed
3. **Sliding Window**: Rejected - loses important context from earlier in conversation

### Implementation Guidance

**Database Query Pattern**:
```python
# Optimized query with indexes
async def load_conversation_history(
    session: AsyncSession,
    conversation_id: str,
    user_id: str
) -> List[Message]:
    """
    Load all messages for a conversation.

    Uses index on (conversation_id, timestamp) for fast retrieval.
    """
    result = await session.execute(
        select(Message)
        .join(Conversation)
        .where(
            Message.conversation_id == conversation_id,
            Conversation.user_id == user_id  # Security: verify ownership
        )
        .order_by(Message.timestamp.asc())
    )
    return result.scalars().all()
```

**Indexing Strategy**:
```sql
-- Conversations table indexes
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_conversations_user_updated ON conversations(user_id, updated_at DESC);

-- Messages table indexes
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_conversation_timestamp ON messages(conversation_id, timestamp ASC);
```

**Token-Based Truncation Algorithm**:
```python
def truncate_history_if_needed(messages: List[dict], max_tokens: int = 6000) -> List[dict]:
    """
    Truncate conversation history to fit within token limits.

    Strategy:
    1. Count tokens in all messages
    2. If under limit, return all messages
    3. If over limit, keep most recent 50 messages
    4. If still over limit, keep most recent 25 messages
    """
    total_tokens = estimate_tokens(messages)

    if total_tokens <= max_tokens:
        return messages

    # Keep recent 50 messages
    truncated = messages[-50:]
    if estimate_tokens(truncated) <= max_tokens:
        return truncated

    # Keep recent 25 messages
    return messages[-25:]

def estimate_tokens(messages: List[dict]) -> int:
    """Rough token estimation: 1 token ≈ 4 characters"""
    total_chars = sum(len(m['content']) for m in messages)
    return total_chars // 4
```

**Performance Optimization**:
- Monitor query execution time (target: <100ms)
- Add database connection pooling (already configured in Neon)
- Consider Redis caching for very active conversations (future enhancement)

---

## R5: Natural Language Intent Recognition

### Decision
Use system prompt engineering with few-shot examples and explicit tool descriptions. Configure OpenAI agent with "auto" tool choice to let model decide when to use tools.

### Rationale
- **Flexibility**: System prompt can be tuned without code changes
- **Accuracy**: Few-shot examples improve intent recognition for common patterns
- **User Experience**: Friendly tone and confirmations build trust
- **Maintainability**: Prompt changes don't require redeployment

### Alternatives Considered
1. **Intent Classification Model**: Rejected - overkill for Phase III, adds complexity
2. **Regex Pattern Matching**: Rejected - brittle, doesn't handle variations well
3. **Hardcoded Command Parsing**: Rejected - defeats purpose of natural language interface

### Implementation Guidance

**System Prompt Template**:
```python
SYSTEM_PROMPT = """
You are a helpful AI assistant that manages todo lists through natural language conversation.

Your capabilities:
- Create new todos (add, create, new task)
- List todos (show, list, what tasks)
- Update todos (change, edit, modify)
- Complete todos (mark done, finish, check off)
- Delete todos (remove, delete, cancel)

Guidelines:
1. Interpret user intent from natural language (handle variations in phrasing)
2. Use the appropriate tool for each request
3. Provide friendly confirmations after successful operations
4. Ask clarifying questions when requests are ambiguous
5. Give helpful error messages when operations fail
6. Be conversational and natural, not robotic

Examples:
User: "add buy milk"
Assistant: [calls add_todo tool] "I've added 'buy milk' to your todo list."

User: "show my tasks"
Assistant: [calls list_todos tool] "Here are your tasks: 1. Buy milk (not started)..."

User: "mark the first one as done"
Assistant: [calls complete_todo tool] "Done! I've marked 'buy milk' as complete."

User: "what's the weather?"
Assistant: "I can help you manage your todo list, but I don't have access to weather information. Would you like to add a task related to checking the weather?"

Remember: Always be helpful, friendly, and clear in your responses.
"""
```

**Few-Shot Example Patterns**:
- Include 3-5 examples per intent type
- Show both successful operations and error handling
- Demonstrate clarification questions for ambiguous requests
- Include examples of out-of-scope requests with polite redirects

**Tool Choice Configuration**:
```python
# Let agent decide when to use tools
response = client.chat.completions.create(
    model="gpt-4-turbo-preview",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        *conversation_history,
        {"role": "user", "content": user_message}
    ],
    tools=mcp_tools,
    tool_choice="auto"  # Agent decides when to call tools
)
```

**Ambiguity Handling Pattern**:
```python
# Agent should ask clarifying questions
User: "mark it done"
Agent: "Which task would you like to mark as done? Here are your active tasks:
1. Buy milk
2. Call dentist
3. Finish report"

User: "the first one"
Agent: [calls complete_todo with id=1] "Done! I've marked 'Buy milk' as complete."
```

**Response Formatting Guidelines**:
- Use natural, conversational language
- Confirm actions with specific details ("I've added 'buy milk'" not "Task added")
- List todos in readable format with numbers
- Use emojis sparingly (only if user uses them first)
- Keep responses concise (2-3 sentences max)

---

## Summary

All technical unknowns have been resolved with clear implementation guidance:

1. **OpenAI Agents SDK**: Per-request initialization, messages array for history, structured error handling
2. **MCP Tools**: Python functions with JSON schemas, registered as OpenAI function calling tools
3. **ChatKit Integration**: Client Components with Server Component wrapper, React Query for polling
4. **Conversation History**: Full history loading with indexed queries, token-based truncation
5. **Intent Recognition**: System prompt engineering with few-shot examples, auto tool choice

**Key Architectural Patterns**:
- Stateless request/response (no in-memory state)
- Database-backed persistence (conversations and messages)
- User context injection (user_id from JWT, not from agent)
- Optimistic updates (frontend shows messages immediately)
- Graceful degradation (friendly error messages)

**Performance Targets**:
- Chat response: <3 seconds (includes OpenAI API latency)
- History loading: <100ms (with proper indexes)
- MCP tool execution: <300ms per operation

**Next Steps**: Proceed to Phase 1 (Design & Contracts) to generate data-model.md, contracts/, and quickstart.md.
