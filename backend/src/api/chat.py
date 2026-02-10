"""
Chat API endpoints.
Handles chat message sending and conversation management.

Rate Limiting Strategy (Future Implementation):
- Implement rate limiting to prevent abuse and manage API costs
- Recommended limits:
  - Per user: 60 requests per minute (1 req/sec average)
  - Per conversation: 20 messages per minute
  - Global: 1000 requests per minute across all users
- Use Redis-based rate limiter (e.g., slowapi, fastapi-limiter)
- Return 429 Too Many Requests with Retry-After header
- Consider tiered limits based on user subscription level
- Monitor Gemini API usage and adjust limits accordingly
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import uuid

from src.database import get_session
from src.api.dependencies import get_current_user_id
from src.models.conversation import ChatRequest, ChatResponse, ConversationListResponse, ConversationDetailResponse
from src.services.chat_service import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["chat"]
)


@router.options("/{user_id}/chat")
async def chat_options(user_id: str):
    """Handle CORS preflight for chat endpoint."""
    return {}


@router.post("/{user_id}/chat", response_model=ChatResponse)
async def send_chat_message(
    user_id: str,
    chat_request: ChatRequest,
    session: AsyncSession = Depends(get_session),
    authenticated_user_id: str = Depends(get_current_user_id)
):
    """
    Send a chat message to the AI agent and receive a response.

    Flow:
    1. Verify JWT token and extract user_id
    2. Validate user_id in path matches token user_id
    3. Load or create conversation
    4. Load conversation history from database
    5. Invoke Gemini agent with full context
    6. Agent executes MCP tools as needed
    7. Persist user message and assistant response
    8. Return assistant response with conversation_id

    Performance target: <3 seconds for 95% of requests

    Args:
        user_id: User ID from URL path (must match JWT token user_id)
        chat_request: Chat request with message and optional conversation_id
        session: Database session (injected)
        authenticated_user_id: User ID from JWT token (injected)

    Returns:
        ChatResponse with conversation_id, message, and timestamp

    Raises:
        400: If validation fails (message too long, invalid format)
        401: If authentication token is invalid or missing
        403: If user_id in path doesn't match token user_id
        404: If conversation_id provided but not found or doesn't belong to user
        500: If Gemini API fails or database error occurs
    """
    # Validate user_id match (security check)
    if user_id != authenticated_user_id:
        logger.warning(f"User ID mismatch: path={user_id}, token={authenticated_user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User ID mismatch - you can only access your own conversations"
        )

    # Validate user_id is valid UUID
    try:
        uuid.UUID(user_id)
    except ValueError:
        logger.warning(f"Invalid user_id format: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )

    # Validate message length
    if len(chat_request.message) > 10000:
        logger.warning(f"Message too long for user {user_id}: {len(chat_request.message)} chars")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message too long (maximum 10,000 characters)"
        )

    try:
        logger.info(f"User {user_id} sending chat message")

        # Process chat message through ChatService
        response = await ChatService.process_chat_message(
            session=session,
            user_id=user_id,
            chat_request=chat_request
        )

        logger.info(f"User {user_id} received chat response for conversation {response.conversation_id}")
        return response

    except ValueError as e:
        # Conversation not found or doesn't belong to user
        logger.warning(f"Chat request failed for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        # Gemini API error or database error
        logger.error(f"Chat request failed for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="I'm having trouble processing your request right now. Please try again in a moment."
        )


@router.get("/{user_id}/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user_id: str,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Number of conversations per page"),
    session: AsyncSession = Depends(get_session),
    authenticated_user_id: str = Depends(get_current_user_id)
):
    """
    List all conversations for a user with pagination.

    Returns conversations ordered by most recently updated first.
    Each conversation includes message count and last message preview.

    Args:
        user_id: User ID from URL path (must match JWT token user_id)
        page: Page number (1-indexed, default 1)
        page_size: Number of conversations per page (1-100, default 20)
        session: Database session (injected)
        authenticated_user_id: User ID from JWT token (injected)

    Returns:
        ConversationListResponse with conversations and pagination info

    Raises:
        401: If authentication token is invalid or missing
        403: If user_id in path doesn't match token user_id
        500: If database error occurs
    """
    # Validate user_id match (security check)
    if user_id != authenticated_user_id:
        logger.warning(f"User ID mismatch: path={user_id}, token={authenticated_user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User ID mismatch - you can only access your own conversations"
        )

    # Validate user_id is valid UUID
    try:
        uuid.UUID(user_id)
    except ValueError:
        logger.warning(f"Invalid user_id format: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )

    try:
        logger.info(f"User {user_id} listing conversations, page {page}")

        response = await ChatService.list_conversations(
            session=session,
            user_id=user_id,
            page=page,
            page_size=page_size
        )

        logger.info(f"User {user_id} retrieved {len(response.conversations)} conversations")
        return response

    except Exception as e:
        logger.error(f"Failed to list conversations for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversations. Please try again in a moment."
        )


@router.get("/{user_id}/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    user_id: str,
    conversation_id: str,
    session: AsyncSession = Depends(get_session),
    authenticated_user_id: str = Depends(get_current_user_id)
):
    """
    Get conversation details with all messages.

    Returns a specific conversation with all messages in chronological order.

    Args:
        user_id: User ID from URL path (must match JWT token user_id)
        conversation_id: Conversation ID (UUID)
        session: Database session (injected)
        authenticated_user_id: User ID from JWT token (injected)

    Returns:
        ConversationDetailResponse with all messages

    Raises:
        401: If authentication token is invalid or missing
        403: If user_id in path doesn't match token user_id
        404: If conversation not found or doesn't belong to user
        500: If database error occurs
    """
    # Validate user_id match (security check)
    if user_id != authenticated_user_id:
        logger.warning(f"User ID mismatch: path={user_id}, token={authenticated_user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User ID mismatch - you can only access your own conversations"
        )

    # Validate user_id is valid UUID
    try:
        uuid.UUID(user_id)
    except ValueError:
        logger.warning(f"Invalid user_id format: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format"
        )

    # Validate conversation_id is valid UUID
    try:
        uuid.UUID(conversation_id)
    except ValueError:
        logger.warning(f"Invalid conversation_id format: {conversation_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid conversation ID format"
        )

    try:
        logger.info(f"User {user_id} retrieving conversation {conversation_id}")

        conversation = await ChatService.get_conversation_detail(
            session=session,
            conversation_id=conversation_id,
            user_id=user_id
        )

        if not conversation:
            logger.warning(f"Conversation {conversation_id} not found or not owned by user {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or does not belong to you"
            )

        logger.info(f"User {user_id} retrieved conversation {conversation_id} with {len(conversation.messages)} messages")
        return conversation

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve conversation {conversation_id} for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation. Please try again in a moment."
        )
