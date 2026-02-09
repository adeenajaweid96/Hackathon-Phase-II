# Tasks: AI-Powered Chat Interface for Todo Management

**Input**: Design documents from `/specs/003-ai-chat-agent/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are NOT included in this task list as they were not explicitly requested in the feature specification.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/src/`, `backend/tests/`
- **Frontend**: `frontend/app/`, `frontend/components/`, `frontend/lib/`
- **Database**: `backend/alembic/versions/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and dependency installation

- [x] T001 Install OpenAI SDK dependency in backend/requirements.txt (add openai>=1.10.0)
- [x] T002 [P] Install ChatKit dependencies in frontend/package.json (add @chatscope/chat-ui-kit-react, @chatscope/chat-ui-kit-styles)
- [x] T003 [P] Configure OpenAI API key in backend/.env (OPENAI_API_KEY, OPENAI_MODEL)
- [x] T004 [P] Configure conversation limits in backend/.env (MAX_CONVERSATION_TOKENS=6000, MAX_HISTORY_MESSAGES=50)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database Schema

- [x] T005 Create database migration file backend/alembic/versions/003_add_conversations_and_messages.py with conversations and messages tables
- [x] T006 Run database migration to create conversations and messages tables with indexes and triggers
- [x] T007 Verify database schema with psql commands (check tables, indexes, trigger)

### Backend Models

- [x] T008 [P] Create Conversation SQLModel entity in backend/src/models/conversation.py with user_id, timestamps, and relationships
- [x] T009 [P] Create Message SQLModel entity in backend/src/models/message.py with conversation_id, role enum, content, timestamp
- [x] T010 [P] Create Pydantic request/response models in backend/src/models/conversation.py (ConversationResponse, ChatRequest, ChatResponse)

### MCP Tools (Foundational - Required by US2)

- [x] T011 [P] Implement add_todo MCP tool in backend/src/services/mcp_service.py with user_id filtering and error handling
- [x] T012 [P] Implement list_todos MCP tool in backend/src/services/mcp_service.py with filter parameter and user_id filtering
- [x] T013 [P] Implement update_todo MCP tool in backend/src/services/mcp_service.py with user_id filtering
- [x] T014 [P] Implement complete_todo MCP tool in backend/src/services/mcp_service.py with user_id filtering
- [x] T015 [P] Implement delete_todo MCP tool in backend/src/services/mcp_service.py with user_id filtering
- [x] T016 Create MCP tool registry with Gemini function schemas in backend/src/services/mcp_service.py

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Send Chat Message and Receive Response (Priority: P1) 🎯 MVP

**Goal**: Enable users to send natural language messages to the AI chatbot and receive intelligent responses. Establish the chat communication channel with conversation persistence.

**Independent Test**: Authenticate a user, send POST request to /api/{user_id}/chat with message "Hello", verify assistant response is returned with valid conversation_id. Send follow-up message with conversation_id, verify conversation history is maintained.

### Implementation for User Story 1

- [x] T017 [P] [US1] Create AgentService class in backend/src/services/agent_service.py with Gemini client initialization
- [x] T018 [P] [US1] Implement system prompt configuration in backend/src/services/agent_service.py with agent behavior guidelines
- [x] T019 [US1] Implement conversation history loading in backend/src/services/agent_service.py (load messages from database, format for Gemini)
- [x] T020 [US1] Implement token-based history truncation in backend/src/services/agent_service.py (keep recent 50 messages if needed)
- [x] T021 [US1] Implement Gemini agent invocation in backend/src/services/agent_service.py (send messages, handle responses)
- [x] T022 [US1] Implement error handling for Gemini API failures in backend/src/services/agent_service.py (translate to user-friendly messages)
- [x] T023 [P] [US1] Create ChatService class in backend/src/services/chat_service.py for conversation orchestration
- [x] T024 [US1] Implement conversation creation logic in backend/src/services/chat_service.py (create new conversation with user_id)
- [x] T025 [US1] Implement conversation loading logic in backend/src/services/chat_service.py (load by id, verify ownership)
- [x] T026 [US1] Implement message persistence logic in backend/src/services/chat_service.py (save user and assistant messages atomically)
- [x] T027 [US1] Implement conversation updated_at refresh in backend/src/services/chat_service.py
- [x] T028 [US1] Create chat API endpoint POST /api/{user_id}/chat in backend/src/api/chat.py with JWT authentication dependency
- [x] T029 [US1] Implement request validation in backend/src/api/chat.py (user_id match, message length)
- [x] T030 [US1] Implement chat endpoint handler in backend/src/api/chat.py (orchestrate conversation, agent, persistence)
- [x] T031 [US1] Implement error responses in backend/src/api/chat.py (401, 403, 404, 500 with user-friendly messages)
- [x] T032 [US1] Register chat router in backend/src/main.py
- [x] T033 [P] [US1] Create chat API client functions in frontend/lib/api/chat.ts (sendMessage, getConversation)
- [x] T034 [P] [US1] Create useChat React Query hook in frontend/lib/hooks/useChat.ts with polling and optimistic updates
- [x] T035 [P] [US1] Create ChatInterface Client Component in frontend/components/chat/ChatInterface.tsx with message state management
- [x] T036 [P] [US1] Create MessageList component in frontend/components/chat/MessageList.tsx to display messages chronologically
- [x] T037 [P] [US1] Create MessageInput component in frontend/components/chat/MessageInput.tsx with form handling and loading state
- [x] T038 [US1] Create chat page Server Component in frontend/app/chat/page.tsx with metadata
- [x] T039 [US1] Add chat navigation link in frontend/app/layout.tsx

**Checkpoint**: At this point, User Story 1 should be fully functional - users can send messages and receive responses with conversation persistence

---

## Phase 4: User Story 2 - Manage Todos via Natural Language (Priority: P2)

**Goal**: Enable users to manage their todo list through natural language commands. The AI agent interprets commands and executes appropriate MCP tool operations.

**Independent Test**: Send natural language commands ("add buy milk", "show my tasks", "mark the first one as done") and verify correct MCP tools are called and todos are created/updated/deleted in database. Verify friendly confirmations are returned.

### Implementation for User Story 2

- [ ] T040 [US2] Register MCP tools with OpenAI agent in backend/src/services/agent_service.py (add tools parameter to agent invocation)
- [ ] T041 [US2] Implement user_id injection for MCP tool calls in backend/src/services/agent_service.py (wrap tool execution with authenticated user_id)
- [ ] T042 [US2] Implement tool call handling in backend/src/services/agent_service.py (execute MCP tools, return results to agent)
- [ ] T043 [US2] Implement tool response formatting in backend/src/services/agent_service.py (translate tool results to natural language)
- [ ] T044 [US2] Add intent recognition examples to system prompt in backend/src/services/agent_service.py (add/list/update/complete/delete variations)
- [ ] T045 [US2] Add friendly confirmation patterns to system prompt in backend/src/services/agent_service.py (success messages for each operation)
- [ ] T046 [US2] Add error message patterns to system prompt in backend/src/services/agent_service.py (user-friendly error translations)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work - users can chat and manage todos via natural language

---

## Phase 5: User Story 3 - Handle Ambiguous Requests with Clarification (Priority: P3)

**Goal**: When user requests are ambiguous, the AI agent asks clarifying questions rather than making assumptions. This prevents incorrect operations.

**Independent Test**: Send ambiguous command "mark it done" when multiple todos exist, verify agent asks which todo to mark complete and lists options. Send unclear message, verify agent provides helpful guidance.

### Implementation for User Story 3

- [ ] T047 [US3] Add ambiguity detection guidelines to system prompt in backend/src/services/agent_service.py (when to ask clarifying questions)
- [ ] T048 [US3] Add clarification question patterns to system prompt in backend/src/services/agent_service.py (how to list options and ask for selection)
- [ ] T049 [US3] Add context-aware response examples to system prompt in backend/src/services/agent_service.py (handle "the first one", "that one" references)
- [ ] T050 [US3] Add out-of-scope request handling to system prompt in backend/src/services/agent_service.py (polite redirects for non-todo requests)
- [ ] T051 [US3] Add empty list handling to system prompt in backend/src/services/agent_service.py (suggest adding first todo when list is empty)

**Checkpoint**: All core chat functionality complete - users can chat, manage todos, and get clarification when needed

---

## Phase 6: User Story 4 - View Conversation History (Priority: P4)

**Goal**: Users can view their past conversations and continue from where they left off. Provides context and continuity.

**Independent Test**: Create multiple conversations, retrieve conversation list, verify all conversations returned with metadata. Request specific conversation, verify all messages returned in chronological order. Attempt to access another user's conversation, verify 403 Forbidden.

### Implementation for User Story 4

- [ ] T052 [P] [US4] Create GET /api/{user_id}/conversations endpoint in backend/src/api/chat.py to list user's conversations
- [ ] T053 [P] [US4] Implement conversation list query in backend/src/services/chat_service.py (filter by user_id, order by updated_at desc)
- [ ] T054 [P] [US4] Create GET /api/{user_id}/conversations/{conversation_id} endpoint in backend/src/api/chat.py to get full conversation
- [ ] T055 [P] [US4] Implement conversation detail query in backend/src/services/chat_service.py (load conversation with all messages)
- [ ] T056 [US4] Add conversation ownership verification in backend/src/services/chat_service.py (return 403 if user doesn't own conversation)
- [ ] T057 [P] [US4] Add getConversations API function in frontend/lib/api/chat.ts
- [ ] T058 [P] [US4] Add getConversationDetail API function in frontend/lib/api/chat.ts
- [ ] T059 [P] [US4] Create ConversationList component in frontend/components/chat/ConversationList.tsx to display conversation history sidebar
- [ ] T060 [US4] Integrate ConversationList into ChatInterface in frontend/components/chat/ChatInterface.tsx with conversation selection
- [ ] T061 [US4] Add conversation switching logic in frontend/lib/hooks/useChat.ts (load selected conversation history)

**Checkpoint**: All user stories complete - full chat functionality with conversation history

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and final validation

- [ ] T062 [P] Add comprehensive logging for chat operations in backend/src/services/chat_service.py (conversation creation, message persistence, errors)
- [ ] T063 [P] Add comprehensive logging for agent operations in backend/src/services/agent_service.py (OpenAI API calls, tool executions, token usage)
- [ ] T064 [P] Add performance monitoring for database queries in backend/src/services/chat_service.py (log query execution times)
- [ ] T065 [P] Add OpenAI API usage tracking in backend/src/services/agent_service.py (log token counts, costs)
- [ ] T066 [P] Optimize conversation history query with proper index usage in backend/src/services/chat_service.py
- [ ] T067 [P] Add rate limiting consideration documentation in backend/src/api/chat.py (comment on future rate limiting strategy)
- [ ] T068 [P] Add mobile responsiveness to ChatInterface in frontend/components/chat/ChatInterface.tsx (responsive layout, touch-friendly)
- [ ] T069 [P] Add loading indicators to MessageInput in frontend/components/chat/MessageInput.tsx (show when agent is processing)
- [ ] T070 [P] Add error display to ChatInterface in frontend/components/chat/ChatInterface.tsx (show user-friendly errors)
- [ ] T071 [P] Add empty state to MessageList in frontend/components/chat/MessageList.tsx (show welcome message when no messages)
- [ ] T072 Validate quickstart.md setup instructions (run through database migration, backend setup, frontend setup)
- [ ] T073 Verify multi-user data isolation (test cross-user conversation access attempts return 403)
- [ ] T074 Verify conversation persistence (test conversation history survives server restart)
- [ ] T075 Verify OpenAI API error handling (test graceful degradation when API is unavailable)
- [ ] T076 Update API documentation with chat endpoint details in backend/src/api/chat.py docstrings

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User Story 1 (P1): Can start after Foundational - No dependencies on other stories
  - User Story 2 (P2): Can start after Foundational - Requires MCP tools from Phase 2
  - User Story 3 (P3): Can start after Foundational - Enhances US1 and US2 but independent
  - User Story 4 (P4): Can start after Foundational - Independent of other stories
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Uses MCP tools but independent of US1
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Enhances US1/US2 but independently testable
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Completely independent of other stories

### Within Each User Story

- Backend services before API endpoints
- API endpoints before frontend components
- Frontend API client before React hooks
- React hooks before UI components
- Core implementation before integration

### Parallel Opportunities

- All Setup tasks (T001-T004) can run in parallel
- Backend models (T008-T010) can run in parallel within Foundational phase
- MCP tools (T011-T015) can run in parallel within Foundational phase
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)
- Within User Story 1: T017-T018, T023, T033-T037 can run in parallel (different files)
- Within User Story 4: T052-T053, T054-T055, T057-T059 can run in parallel
- All Polish tasks (T062-T071) can run in parallel

---

## Parallel Example: User Story 1

```bash
# After Foundational phase completes, launch these tasks in parallel:

# Backend services (different files, no dependencies):
Task T017: "Create AgentService class in backend/src/services/agent_service.py"
Task T018: "Implement system prompt configuration in backend/src/services/agent_service.py"
Task T023: "Create ChatService class in backend/src/services/chat_service.py"

# Frontend components (different files, no dependencies):
Task T033: "Create chat API client functions in frontend/lib/api/chat.ts"
Task T034: "Create useChat React Query hook in frontend/lib/hooks/useChat.ts"
Task T035: "Create ChatInterface Client Component in frontend/components/chat/ChatInterface.tsx"
Task T036: "Create MessageList component in frontend/components/chat/MessageList.tsx"
Task T037: "Create MessageInput component in frontend/components/chat/MessageInput.tsx"
```

---

## Parallel Example: Foundational Phase

```bash
# Within Phase 2, these can run in parallel after database migration:

# Backend models (different files):
Task T008: "Create Conversation SQLModel entity in backend/src/models/conversation.py"
Task T009: "Create Message SQLModel entity in backend/src/models/message.py"
Task T010: "Create Pydantic request/response models in backend/src/models/conversation.py"

# MCP tools (different functions in same file, but can be written in parallel):
Task T011: "Implement add_todo MCP tool in backend/src/services/mcp_service.py"
Task T012: "Implement list_todos MCP tool in backend/src/services/mcp_service.py"
Task T013: "Implement update_todo MCP tool in backend/src/services/mcp_service.py"
Task T014: "Implement complete_todo MCP tool in backend/src/services/mcp_service.py"
Task T015: "Implement delete_todo MCP tool in backend/src/services/mcp_service.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T016) - CRITICAL, blocks all stories
3. Complete Phase 3: User Story 1 (T017-T039)
4. **STOP and VALIDATE**: Test User Story 1 independently
   - Send "Hello" message, verify response
   - Send follow-up message, verify conversation history maintained
   - Test with multiple users, verify data isolation
5. Deploy/demo if ready - **This is your MVP!**

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 (T017-T039) → Test independently → Deploy/Demo (MVP - basic chat!)
3. Add User Story 2 (T040-T046) → Test independently → Deploy/Demo (chat + todo management!)
4. Add User Story 3 (T047-T051) → Test independently → Deploy/Demo (chat + todos + clarification!)
5. Add User Story 4 (T052-T061) → Test independently → Deploy/Demo (full feature set!)
6. Add Polish (T062-T076) → Final validation → Production ready
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (T001-T016)
2. Once Foundational is done:
   - Developer A: User Story 1 (T017-T039) - Chat communication
   - Developer B: User Story 2 (T040-T046) - Todo management
   - Developer C: User Story 4 (T052-T061) - Conversation history
   - Developer D: User Story 3 (T047-T051) - Clarification (quick, can help others)
3. Stories complete and integrate independently
4. Team completes Polish together (T062-T076)

---

## Agent Assignments

Per constitution Principle III (Stack-Specific Agent Assignment):

### Phase 2: Foundational
- **T005-T007** (Database): `neon-db-optimizer` agent
- **T008-T010** (Backend Models): `fastapi-performance-optimizer` agent
- **T011-T016** (MCP Tools): `general-purpose` agent (AI/MCP integration)

### Phase 3: User Story 1
- **T017-T022** (Agent Service): `general-purpose` agent (OpenAI Agents SDK)
- **T023-T027** (Chat Service): `fastapi-performance-optimizer` agent
- **T028-T032** (Chat API): `fastapi-performance-optimizer` agent
- **T033-T039** (Frontend): `nextjs-performance-architect` agent

### Phase 4: User Story 2
- **T040-T046** (MCP Integration): `general-purpose` agent (AI/MCP)

### Phase 5: User Story 3
- **T047-T051** (Prompt Engineering): `general-purpose` agent (AI behavior)

### Phase 6: User Story 4
- **T052-T056** (Backend): `fastapi-performance-optimizer` agent
- **T057-T061** (Frontend): `nextjs-performance-architect` agent

### Phase 7: Polish
- **T062-T067** (Backend): `fastapi-performance-optimizer` agent
- **T068-T071** (Frontend): `nextjs-performance-architect` agent
- **T072-T076** (Validation): `general-purpose` agent

---

## Notes

- [P] tasks = different files, no dependencies - can run in parallel
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- MCP tools are foundational because User Story 2 depends on them
- User Story 3 enhances US1/US2 but doesn't block them
- User Story 4 is completely independent
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence

---

## Task Summary

**Total Tasks**: 76 tasks

**Tasks per Phase**:
- Phase 1 (Setup): 4 tasks
- Phase 2 (Foundational): 12 tasks
- Phase 3 (User Story 1 - P1): 23 tasks
- Phase 4 (User Story 2 - P2): 7 tasks
- Phase 5 (User Story 3 - P3): 5 tasks
- Phase 6 (User Story 4 - P4): 10 tasks
- Phase 7 (Polish): 15 tasks

**Parallel Opportunities**: 35 tasks marked [P] can run in parallel with other tasks

**Independent Test Criteria**:
- US1: Send message, receive response, conversation persists
- US2: Send todo commands, verify MCP tools execute, todos created/updated
- US3: Send ambiguous request, verify clarification question
- US4: List conversations, view conversation detail, verify ownership

**Suggested MVP Scope**: Phase 1 + Phase 2 + Phase 3 (User Story 1 only) = 39 tasks

**Format Validation**: ✅ All tasks follow checklist format with checkbox, ID, optional [P] and [Story] labels, and file paths
