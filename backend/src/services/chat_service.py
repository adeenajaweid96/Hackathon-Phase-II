"""
Chat service for conversation management.
Handles conversation creation, loading, and message persistence.
"""
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from datetime import datetime
import uuid
import logging

from src.models.conversation import Conversation, ChatRequest, ChatResponse, ConversationListItem, ConversationListResponse, ConversationDetailResponse, MessageResponse
from src.models.message import Message, MessageRole
from src.services.agent_service import AgentService

logger = logging.getLogger(__name__)


class ChatService:
    """
    Service for managing chat conversations and messages.

    Handles:
    - Conversation creation and loading
    - Message persistence
    - Conversation history retrieval
    - Agent orchestration
    """

    @staticmethod
    async def create_conversation(
        session: AsyncSession,
        user_id: str
    ) -> Conversation:
        """
        Create a new conversation for a user.

        Args:
            session: Database session
            user_id: User ID (UUID string)

        Returns:
            Conversation: Newly created conversation
        """
        start_time = datetime.utcnow()
        try:
            logger.info(f"[ChatService] Creating new conversation for user {user_id}")

            conversation = Conversation(
                user_id=uuid.UUID(user_id),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )

            session.add(conversation)

            db_start = datetime.utcnow()
            await session.commit()
            db_duration = (datetime.utcnow() - db_start).total_seconds()

            await session.refresh(conversation)

            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"[ChatService] Created conversation {conversation.id} for user {user_id} in {total_duration:.3f}s (DB: {db_duration:.3f}s)")
            return conversation

        except Exception as e:
            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"[ChatService] Error creating conversation for user {user_id} after {total_duration:.3f}s: {str(e)}")
            await session.rollback()
            raise

    @staticmethod
    async def load_conversation(
        session: AsyncSession,
        conversation_id: str,
        user_id: str
    ) -> Optional[Conversation]:
        """
        Load an existing conversation and verify ownership.

        Args:
            session: Database session
            conversation_id: Conversation ID (UUID string)
            user_id: User ID (UUID string)

        Returns:
            Conversation if found and owned by user, None otherwise
        """
        try:
            logger.info(f"Loading conversation {conversation_id} for user {user_id}")

            result = await session.execute(
                select(Conversation).where(
                    Conversation.id == uuid.UUID(conversation_id),
                    Conversation.user_id == uuid.UUID(user_id)
                )
            )
            conversation = result.scalar_one_or_none()

            if conversation:
                logger.info(f"Loaded conversation {conversation_id} for user {user_id}")
            else:
                logger.warning(f"Conversation {conversation_id} not found or not owned by user {user_id}")

            return conversation

        except Exception as e:
            logger.error(f"Error loading conversation {conversation_id}: {str(e)}")
            raise

    @staticmethod
    async def load_conversation_history(
        session: AsyncSession,
        conversation_id: uuid.UUID
    ) -> List[Dict[str, Any]]:
        """
        Load all messages for a conversation in chronological order.

        Args:
            session: Database session
            conversation_id: Conversation ID (UUID)

        Returns:
            List of message dicts with role and content
        """
        start_time = datetime.utcnow()
        try:
            logger.info(f"[ChatService] Loading conversation history for {conversation_id}")

            db_start = datetime.utcnow()
            result = await session.execute(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.timestamp.asc())
            )
            messages = result.scalars().all()
            db_duration = (datetime.utcnow() - db_start).total_seconds()

            history = [
                {
                    "role": msg.role.value,
                    "content": msg.content,
                    "timestamp": msg.timestamp
                }
                for msg in messages
            ]

            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"[ChatService] Loaded {len(history)} messages for conversation {conversation_id} in {total_duration:.3f}s (DB: {db_duration:.3f}s)")
            return history

        except Exception as e:
            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"[ChatService] Error loading conversation history for {conversation_id} after {total_duration:.3f}s: {str(e)}")
            raise

    @staticmethod
    async def persist_messages(
        session: AsyncSession,
        conversation_id: uuid.UUID,
        user_message: str,
        assistant_message: str
    ) -> None:
        """
        Persist user and assistant messages atomically.

        Args:
            session: Database session
            conversation_id: Conversation ID (UUID)
            user_message: User's message content
            assistant_message: Assistant's response content

        Raises:
            Exception: If persistence fails
        """
        start_time = datetime.utcnow()
        try:
            logger.info(f"[ChatService] Persisting messages for conversation {conversation_id}")
            logger.debug(f"[ChatService] User message length: {len(user_message)} chars")
            logger.debug(f"[ChatService] Assistant message length: {len(assistant_message)} chars")

            now = datetime.utcnow()

            # Create user message
            user_msg = Message(
                conversation_id=conversation_id,
                role=MessageRole.USER,
                content=user_message,
                timestamp=now
            )

            # Create assistant message
            assistant_msg = Message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=assistant_message,
                timestamp=now
            )

            session.add(user_msg)
            session.add(assistant_msg)

            # Update conversation updated_at
            result = await session.execute(
                select(Conversation).where(Conversation.id == conversation_id)
            )
            conversation = result.scalar_one()
            conversation.updated_at = now

            db_start = datetime.utcnow()
            await session.commit()
            db_duration = (datetime.utcnow() - db_start).total_seconds()

            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"[ChatService] Persisted 2 messages for conversation {conversation_id} in {total_duration:.3f}s (DB: {db_duration:.3f}s)")

        except Exception as e:
            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"[ChatService] Error persisting messages for conversation {conversation_id} after {total_duration:.3f}s: {str(e)}")
            await session.rollback()
            raise

    @staticmethod
    async def process_chat_message(
        session: AsyncSession,
        user_id: str,
        chat_request: ChatRequest
    ) -> ChatResponse:
        """
        Process a chat message end-to-end.

        Orchestrates:
        1. Load or create conversation
        2. Load conversation history
        3. Invoke AI agent
        4. Persist messages
        5. Return response

        Args:
            session: Database session
            user_id: Authenticated user ID (UUID string)
            chat_request: Chat request with message and optional conversation_id

        Returns:
            ChatResponse with conversation_id, message, and timestamp

        Raises:
            Exception: If any step fails
        """
        try:
            logger.info(f"Processing chat message for user {user_id}")

            # Step 1: Load or create conversation
            if chat_request.conversation_id:
                conversation = await ChatService.load_conversation(
                    session,
                    str(chat_request.conversation_id),
                    user_id
                )
                if not conversation:
                    raise ValueError("Conversation not found or does not belong to you")
            else:
                conversation = await ChatService.create_conversation(session, user_id)

            # Step 2: Load conversation history
            conversation_history = await ChatService.load_conversation_history(
                session,
                conversation.id
            )

            # Step 3: Invoke AI agent
            agent_service = AgentService()
            assistant_message = await agent_service.generate_response(
                user_message=chat_request.message,
                conversation_history=conversation_history,
                session=session,
                user_id=user_id
            )

            # Step 4: Persist messages
            await ChatService.persist_messages(
                session,
                conversation.id,
                chat_request.message,
                assistant_message
            )

            # Step 5: Return response
            response = ChatResponse(
                conversation_id=conversation.id,
                message=assistant_message,
                timestamp=datetime.utcnow()
            )

            logger.info(f"Successfully processed chat message for user {user_id}")
            return response

        except Exception as e:
            logger.error(f"Error processing chat message for user {user_id}: {str(e)}")
            raise

    @staticmethod
    async def list_conversations(
        session: AsyncSession,
        user_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> ConversationListResponse:
        """
        List all conversations for a user with pagination.

        Performance Optimization:
        - Uses composite index (user_id, updated_at) for efficient filtering and sorting
        - Pagination with OFFSET/LIMIT to avoid loading all conversations
        - Separate queries for count and data to optimize performance
        - Consider adding Redis caching for frequently accessed conversation lists

        Args:
            session: Database session
            user_id: User ID (UUID string)
            page: Page number (1-indexed)
            page_size: Number of conversations per page

        Returns:
            ConversationListResponse with conversations and pagination info
        """
        start_time = datetime.utcnow()
        try:
            logger.info(f"[ChatService] Listing conversations for user {user_id}, page {page}")

            # Calculate offset
            offset = (page - 1) * page_size

            # Get total count - uses index on user_id
            count_start = datetime.utcnow()
            count_result = await session.execute(
                select(func.count(Conversation.id))
                .where(Conversation.user_id == uuid.UUID(user_id))
            )
            total = count_result.scalar_one()
            count_duration = (datetime.utcnow() - count_start).total_seconds()
            logger.debug(f"[ChatService] Count query completed in {count_duration:.3f}s")

            # Get conversations with message preview - uses composite index (user_id, updated_at)
            query_start = datetime.utcnow()
            result = await session.execute(
                select(Conversation)
                .where(Conversation.user_id == uuid.UUID(user_id))
                .order_by(desc(Conversation.updated_at))
                .offset(offset)
                .limit(page_size)
            )
            conversations = result.scalars().all()
            query_duration = (datetime.utcnow() - query_start).total_seconds()
            logger.debug(f"[ChatService] Conversation query completed in {query_duration:.3f}s")

            # Build conversation list items with message previews
            conversation_items = []
            preview_start = datetime.utcnow()
            for conv in conversations:
                # Get message count and last message - uses index on conversation_id
                msg_result = await session.execute(
                    select(Message)
                    .where(Message.conversation_id == conv.id)
                    .order_by(desc(Message.timestamp))
                    .limit(1)
                )
                last_message = msg_result.scalar_one_or_none()

                # Get message count
                count_result = await session.execute(
                    select(func.count(Message.id))
                    .where(Message.conversation_id == conv.id)
                )
                message_count = count_result.scalar_one()

                conversation_items.append(ConversationListItem(
                    id=conv.id,
                    user_id=conv.user_id,
                    created_at=conv.created_at,
                    updated_at=conv.updated_at,
                    message_count=message_count,
                    last_message_preview=last_message.content[:100] if last_message else None,
                    last_message_timestamp=last_message.timestamp if last_message else None
                ))
            preview_duration = (datetime.utcnow() - preview_start).total_seconds()
            logger.debug(f"[ChatService] Message preview queries completed in {preview_duration:.3f}s")

            has_more = (offset + len(conversations)) < total

            response = ConversationListResponse(
                conversations=conversation_items,
                total=total,
                page=page,
                page_size=page_size,
                has_more=has_more
            )

            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(f"[ChatService] Listed {len(conversation_items)} conversations for user {user_id} in {total_duration:.3f}s")
            logger.debug(f"[ChatService] Performance breakdown - Count: {count_duration:.3f}s, Query: {query_duration:.3f}s, Previews: {preview_duration:.3f}s")
            return response

        except Exception as e:
            total_duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(f"[ChatService] Error listing conversations for user {user_id} after {total_duration:.3f}s: {str(e)}")
            raise

    @staticmethod
    async def get_conversation_detail(
        session: AsyncSession,
        conversation_id: str,
        user_id: str
    ) -> Optional[ConversationDetailResponse]:
        """
        Get conversation details with all messages.

        Args:
            session: Database session
            conversation_id: Conversation ID (UUID string)
            user_id: User ID (UUID string)

        Returns:
            ConversationDetailResponse with all messages, or None if not found
        """
        try:
            logger.info(f"Getting conversation detail {conversation_id} for user {user_id}")

            # Load conversation and verify ownership
            conversation = await ChatService.load_conversation(
                session,
                conversation_id,
                user_id
            )

            if not conversation:
                return None

            # Load all messages
            result = await session.execute(
                select(Message)
                .where(Message.conversation_id == uuid.UUID(conversation_id))
                .order_by(Message.timestamp.asc())
            )
            messages = result.scalars().all()

            # Build response
            message_responses = [
                MessageResponse(
                    id=msg.id,
                    conversation_id=msg.conversation_id,
                    role=msg.role.value,
                    content=msg.content,
                    timestamp=msg.timestamp
                )
                for msg in messages
            ]

            response = ConversationDetailResponse(
                id=conversation.id,
                user_id=conversation.user_id,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at,
                messages=message_responses
            )

            logger.info(f"Retrieved conversation {conversation_id} with {len(message_responses)} messages")
            return response

        except Exception as e:
            logger.error(f"Error getting conversation detail {conversation_id}: {str(e)}")
            raise
