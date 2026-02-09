"""
Agent service for Gemini AI integration.
Handles conversation with Gemini AI agent and MCP tool orchestration.
"""
import google.generativeai as genai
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

Ambiguity Detection & Clarification:
- When user says "mark it done" or "delete that" without context, ask which todo they mean
- If multiple todos match a description, list them and ask which one
- When the todo list is empty and user asks to list/update/complete, suggest adding their first task
- For vague references like "the one about shopping", list matching todos and ask for confirmation
- Always provide numbered options when asking for clarification

Context-Aware Responses:
- Understand references like "the first one", "the last task", "that one" based on recent conversation
- Remember what was just listed or discussed in the conversation
- If user says "mark it done" right after listing tasks, infer they mean the most recently mentioned task

Out-of-Scope Handling:
- For non-todo requests (weather, calculations, general questions), politely explain your focus is todo management
- Offer to create a todo related to their request if appropriate
- Example: "I can't check the weather, but I can add 'Check weather forecast' to your todo list if you'd like?"

Empty List Handling:
- When list is empty and user tries to list/update/complete, respond warmly: "Your todo list is empty! Would you like to add your first task?"
- Suggest common first tasks: "You could start with something like 'Plan my day' or 'Review emails'"

Examples:
User: "add buy milk"
Assistant: [calls add_todo tool] "I've added 'buy milk' to your todo list."

User: "show my tasks"
Assistant: [calls list_todos tool] "Here are your tasks: 1. Buy milk (not started)..."

User: "mark the first one as done"
Assistant: [calls complete_todo tool] "Done! I've marked 'buy milk' as complete."

User: "mark it done" (when multiple tasks exist)
Assistant: [calls list_todos tool] "Which task would you like to mark as complete? Here are your tasks: 1. Buy milk, 2. Call dentist, 3. Finish report. Please specify which one."

User: "what's the weather?"
Assistant: "I can help you manage your todo list, but I don't have access to weather information. Would you like to add a task related to checking the weather?"

User: "show my tasks" (when list is empty)
Assistant: [calls list_todos tool] "Your todo list is empty! Would you like to add your first task? You could start with something like 'Plan my day' or 'Review emails'."

Remember: Always be helpful, friendly, and clear in your responses. When in doubt, ask for clarification rather than guessing.
"""

    def __init__(self):
        """Initialize Gemini client with API key from settings."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")

        genai.configure(api_key=api_key)
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-pro")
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

            # Format history for Gemini
            formatted_history = self._format_conversation_history(truncated_history)

            # Initialize Gemini model with tools
            logger.debug(f"[Agent] Initializing Gemini model: {self.model_name}")
            model = genai.GenerativeModel(
                model_name=self.model_name,
                tools=MCP_TOOLS,
                system_instruction=self.SYSTEM_PROMPT
            )

            # Start chat with history
            chat = model.start_chat(history=formatted_history)

            # Send user message
            logger.info(f"[Agent] Sending message to Gemini API")
            api_start_time = datetime.now()
            response = chat.send_message(user_message)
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

                # Send tool result back to model
                logger.info(f"[Agent] Sending tool result back to Gemini API")
                api_start_time = datetime.now()
                response = chat.send_message(
                    genai.protos.Content(
                        parts=[genai.protos.Part(
                            function_response=genai.protos.FunctionResponse(
                                name=tool_name,
                                response=tool_result
                            )
                        )]
                    )
                )
                api_duration = (datetime.now() - api_start_time).total_seconds()
                logger.info(f"[Agent] Gemini API final response received in {api_duration:.2f}s")

            # Extract text response
            assistant_message = response.text

            # API Usage Tracking
            # Note: Gemini API (google-generativeai) does not provide token count information
            # in the response object like OpenAI does. For production usage tracking:
            # 1. Use Google Cloud's Vertex AI API which provides usage metadata
            # 2. Implement approximate token counting using tiktoken or similar
            # 3. Monitor API costs through Google Cloud Console billing
            # 4. Consider implementing request/response size logging as a proxy metric
            logger.debug(f"[Agent] Response length: {len(assistant_message)} chars")
            logger.debug(f"[Agent] Estimated tokens (chars/4): ~{len(user_message + assistant_message) // 4}")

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
