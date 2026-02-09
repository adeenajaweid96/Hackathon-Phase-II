---
id: 002
title: Phase III AI Chatbot Constitution
stage: constitution
date: 2026-02-08
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: 003-todo-frontend
user: hp
command: /sp.constitution
labels: ["constitution", "phase-iii", "ai-chatbot", "mcp", "openai-agents", "stateless-architecture"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - none
---

## Prompt

Create Phase III constitution for "Todo AI Chatbot" project.

Objective: Build a stateless, AI-powered chatbot that manages todos via natural language using OpenAI Agents SDK, Model Context Protocol (MCP), FastAPI backend, ChatKit frontend, and PostgreSQL database.

Key Principles:
- Follow Agentic Dev Stack strictly: Spec → Plan → Tasks → Claude Code implementation
- No manual coding allowed
- Stateless architecture for chat and MCP tools
- Natural language intent mapping
- Database-backed persistence for conversations and messages
- Friendly confirmations and error handling

This will guide creation of two feature specs:
1. AI Chat & Agent Spec (specs/003-ai-chat-agent.md) - Chat API, stateless conversation flow, agent behavior, tool selection
2. MCP Task Server Spec (specs/004-mcp-task-server.md) - MCP server, stateless tools, tool contracts, schemas

## Response snapshot

Updated constitution from version 1.0.0 to 1.1.0 (MINOR version bump) with Phase III AI chatbot principles.

**Added Principles:**
- Principle VII: Stateless Architecture - AI chat conversations and MCP tools must be stateless with database-backed persistence
- Principle VIII: Natural Language Intent Mapping - AI agent must interpret natural language and map to MCP tools with friendly feedback
- Principle IX: Conversation Persistence - All conversations and messages must be persisted to database with user scoping

**Modified Principles:**
- Principle III: Added AI Agent Development → general-purpose agent assignment
- Principle IV: Extended authentication requirements to AI chat endpoints
- Principle V: Extended data isolation to conversations and messages
- Principle VI: Added OpenAI Agents SDK and Model Context Protocol to mandatory stack

**New Sections:**
- AI & MCP Stack Requirements - OpenAI Agents SDK, MCP tools, conversation management
- Phase III Development Workflow - Specific workflow for AI chat and MCP server specs

**Quality Gates Updated:**
- Added AI agent behavior validation
- Added MCP tool statefulness checks
- Added conversation persistence validation
- Added cross-user conversation access tests

## Outcome

- ✅ Impact: Constitution updated to v1.1.0 with three new mandatory principles for AI chatbot development
- 🧪 Tests: No tests (constitution document)
- 📁 Files: 1 file modified (.specify/memory/constitution.md)
- 🔁 Next prompts: Create specs/003-ai-chat-agent.md and specs/004-mcp-task-server.md specifications
- 🧠 Reflection: Constitution now provides clear governance for stateless AI architecture, ensuring all AI features follow the same security and multi-user isolation principles as the existing todo system

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A (constitution update)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Validate that the new principles are sufficient for AI chat and MCP implementation by creating the two feature specifications
