"""
Agent service for Gemini AI integration.
Handles conversation with Gemini AI agent and MCP tool orchestration.
"""
from google import genai
from google.genai import types
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import os

from src.config import settings
from src.services.mcp_service import MCP_TOOLS, execute_tool
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class AgentService:
    """
    Service for managing Gemini AI agent interactions.

    Handles:
    - Gemini client initialization
    - System prompt configuration
    - Conversation history management
    - Tool execution orchestration
    """

    # System prompt for Gemini agent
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

Remember: Always be helpful, friendly, and clear in your responses.
"""

    def __init__(self):
        """Initialize Gemini client with API key from settings."""
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")

        self.client = genai.Client(api_key=api_key)
        self.model_name = settings.GEMINI_MODEL
        logger.info(f"AgentService initialized with model: {self.model_name}")

    def _format_conversation_history(self, messages: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Format conversation history for Gemini API.

        Args:
            messages: List of message dicts with role and content

        Returns:
            List of formatted messages for Gemini
        """
        formatted = []
        for msg in messages:
            # Gemini uses 'user' and 'model' roles
            role = "user" if msg["role"] == "user" else "model"
            formatted.append({
                "role": role,
                "parts": [msg["content"]]
            })
        return formatted

    def _truncate_history_if_needed(
        self,
        messages: List[Dict[str, Any]],
        max_messages: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Truncate conversation history to fit within token limits.

        Strategy:
        1. Keep most recent N messages
        2. Always preserve system context

        Args:
            messages: Full conversation history
            max_messages: Maximum number of messages to keep

        Returns:
            Truncated message list
        """
        if len(messages) <= max_messages:
            return messages

        logger.info(f"Truncating conversation history from {len(messages)} to {max_messages} messages")
        return messages[-max_messages:]

    async def generate_response(
        self,
        user_message: str,
        conversation_history: List[Dict[str, Any]],
        session: AsyncSession,
        user_id: str
    ) -> str:
        """
        Generate AI response using Gemini with tool support.

        Args:
            user_message: Current user message
            conversation_history: Previous messages in conversation
            session: Database session for tool execution
            user_id: Authenticated user ID

        Returns:
            str: Assistant's response message

        Raises:
            Exception: If Gemini API call fails
        """
        start_time = datetime.now()
        tool_calls_made = []

        try:
            logger.info(f"[Agent] Starting response generation for user {user_id}")
            logger.debug(f"[Agent] User message: {user_message[:100]}...")
            logger.debug(f"[Agent] Conversation history length: {len(conversation_history)} messages")

            # Truncate history if needed
            max_messages = int(os.getenv("MAX_HISTORY_MESSAGES", "50"))
            truncated_history = self._truncate_history_if_needed(
                conversation_history,
                max_messages
            )

            if len(truncated_history) < len(conversation_history):
                logger.info(f"[Agent] Truncated history from {len(conversation_history)} to {len(truncated_history)} messages")

            # Build conversation contents for new API
            contents = []
            for msg in truncated_history:
                role = "user" if msg["role"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))

            # Add current user message
            contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

            # Convert MCP tools to new format
            tools = [types.Tool(function_declarations=[
                types.FunctionDeclaration(
                    name=tool["name"],
                    description=tool["description"],
                    parameters=tool["parameters"]
                )
                for tool in MCP_TOOLS
            ])]

            # Generate response with tools
            logger.info(f"[Agent] Sending message to Gemini API")
            api_start_time = datetime.now()

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=self.SYSTEM_PROMPT,
                    tools=tools
                )
            )

            api_duration = (datetime.now() - api_start_time).total_seconds()
            logger.info(f"[Agent] Gemini API response received in {api_duration:.2f}s")

            # Check if model wants to call a function
            if response.candidates[0].content.parts[0].function_call:
                function_call = response.candidates[0].content.parts[0].function_call
                tool_name = function_call.name
                tool_params = dict(function_call.args)

                logger.info(f"[Agent] Tool call requested: {tool_name}")
                logger.debug(f"[Agent] Tool parameters: {tool_params}")
                tool_calls_made.append(tool_name)

                # Execute the tool
                tool_start_time = datetime.now()
                tool_result = await execute_tool(
                    tool_name=tool_name,
                    tool_params=tool_params,
                    session=session,
                    user_id=user_id
                )
                tool_duration = (datetime.now() - tool_start_time).total_seconds()
                logger.info(f"[Agent] Tool {tool_name} executed in {tool_duration:.2f}s")
                logger.debug(f"[Agent] Tool result: {str(tool_result)[:200]}...")

                # Add function call and result to contents
                contents.append(response.candidates[0].content)
                contents.append(types.Content(
                    role="user",
                    parts=[types.Part(
                        function_response=types.FunctionResponse(
                            name=tool_name,
                            response=tool_result
                        )
                    )]
                ))

                # Get final response
                logger.info(f"[Agent] Sending tool result back to Gemini API")
                api_start_time = datetime.now()

                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=self.SYSTEM_PROMPT,
                        tools=tools
                    )
                )

                api_duration = (datetime.now() - api_start_time).total_seconds()
                logger.info(f"[Agent] Gemini API final response received in {api_duration:.2f}s")

            # Extract text response
            assistant_message = response.text

            total_duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"[Agent] Response generation completed in {total_duration:.2f}s")
            logger.info(f"[Agent] Tools called: {tool_calls_made if tool_calls_made else 'None'}")
            logger.debug(f"[Agent] Assistant response: {assistant_message[:100]}...")

            return assistant_message

        except Exception as e:
            total_duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"[Agent] Error generating response for user {user_id} after {total_duration:.2f}s: {str(e)}")
            logger.error(f"[Agent] Tools called before error: {tool_calls_made}")
            raise Exception("I'm having trouble processing your request right now. Please try again in a moment.")
