"""
MCP (Model Context Protocol) tools for todo operations.
These tools are called by the Gemini AI agent to perform todo operations.
"""
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.todo import TodoCreate, TodoUpdate, TodoComplete
from src.services.todo_service import TodoService
import logging

logger = logging.getLogger(__name__)


async def add_todo(
    session: AsyncSession,
    title: str,
    user_id: str,
    description: Optional[str] = None,
    priority: str = "medium",
    status: str = "not_started"
) -> Dict[str, Any]:
    """
    Add a new todo for the user.

    This tool is called by the AI agent when the user wants to create a task.

    Args:
        session: Database session
        title: Todo title (required, 1-200 characters)
        user_id: User ID from authenticated context (injected by agent service)
        description: Optional detailed description
        priority: Task priority (low, medium, high)
        status: Initial status (not_started, in_progress, completed)

    Returns:
        dict: {"success": bool, "todo": dict | None, "error": str | None}
    """
    try:
        logger.info(f"MCP Tool: add_todo called for user {user_id} with title '{title}'")

        # Create todo using existing service
        todo = await TodoService.create_todo(
            session,
            TodoCreate(
                title=title,
                description=description,
                priority=priority,
                status=status
            ),
            user_id
        )

        logger.info(f"MCP Tool: add_todo created todo {todo.id} for user {user_id}")

        return {
            "success": True,
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "description": todo.description,
                "priority": todo.priority,
                "status": todo.status,
                "completed": todo.completed,
                "created_at": todo.created_at.isoformat()
            },
            "error": None
        }
    except ValueError as e:
        logger.warning(f"MCP Tool: add_todo validation error for user {user_id}: {str(e)}")
        return {
            "success": False,
            "todo": None,
            "error": f"Failed to create todo. {str(e)}"
        }
    except Exception as e:
        logger.error(f"MCP Tool: add_todo failed for user {user_id}: {str(e)}")
        return {
            "success": False,
            "todo": None,
            "error": "Failed to create todo. Please try again."
        }


# Gemini function declaration for add_todo
ADD_TODO_FUNCTION = {
    "name": "add_todo",
    "description": "Create a new todo item for the user. Use this when the user wants to add a task, create a reminder, or add something to their list.",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "The todo title or task description (required, 1-200 characters)"
            },
            "description": {
                "type": "string",
                "description": "Optional detailed description of the task"
            },
            "priority": {
                "type": "string",
                "enum": ["low", "medium", "high"],
                "description": "Task priority level (default: medium)"
            },
            "status": {
                "type": "string",
                "enum": ["not_started", "in_progress", "completed"],
                "description": "Initial task status (default: not_started)"
            }
        },
        "required": ["title"]
    }
}


async def list_todos(
    session: AsyncSession,
    user_id: str,
    filter: str = "all"
) -> Dict[str, Any]:
    """
    Get all todos for the user.

    This tool is called by the AI agent when the user wants to see their tasks.

    Args:
        session: Database session
        user_id: User ID from authenticated context (injected by agent service)
        filter: Filter by status - 'all', 'active', or 'completed'

    Returns:
        dict: {"success": bool, "todos": list, "count": int, "error": str | None}
    """
    try:
        logger.info(f"MCP Tool: list_todos called for user {user_id} with filter '{filter}'")

        # Get all todos for user
        todos = await TodoService.get_user_todos(session, user_id)

        # Apply filter
        if filter == "active":
            todos = [t for t in todos if not t.completed]
        elif filter == "completed":
            todos = [t for t in todos if t.completed]

        logger.info(f"MCP Tool: list_todos returned {len(todos)} todos for user {user_id}")

        return {
            "success": True,
            "todos": [
                {
                    "id": todo.id,
                    "title": todo.title,
                    "description": todo.description,
                    "priority": todo.priority,
                    "status": todo.status,
                    "completed": todo.completed,
                    "created_at": todo.created_at.isoformat()
                }
                for todo in todos
            ],
            "count": len(todos),
            "error": None
        }
    except Exception as e:
        logger.error(f"MCP Tool: list_todos failed for user {user_id}: {str(e)}")
        return {
            "success": False,
            "todos": [],
            "count": 0,
            "error": "Failed to retrieve todos. Please try again."
        }


# Gemini function declaration for list_todos
LIST_TODOS_FUNCTION = {
    "name": "list_todos",
    "description": "Get all todos for the user. Use this when the user wants to see their tasks, check their list, or review what they need to do.",
    "parameters": {
        "type": "object",
        "properties": {
            "filter": {
                "type": "string",
                "enum": ["all", "active", "completed"],
                "description": "Filter todos by status: 'all' (default), 'active' (not completed), or 'completed'"
            }
        },
        "required": []
    }
}


async def update_todo(
    session: AsyncSession,
    todo_id: int,
    user_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update a todo's details.

    This tool is called by the AI agent when the user wants to change, edit, or modify a task.

    Args:
        session: Database session
        todo_id: ID of the todo to update
        user_id: User ID from authenticated context (injected by agent service)
        title: New title (optional)
        description: New description (optional)
        priority: New priority (optional)
        status: New status (optional)

    Returns:
        dict: {"success": bool, "todo": dict | None, "error": str | None}
    """
    try:
        logger.info(f"MCP Tool: update_todo called for user {user_id}, todo {todo_id}")

        # Update todo using existing service
        todo = await TodoService.update_todo_details(
            session,
            todo_id,
            user_id,
            TodoUpdate(
                title=title,
                description=description,
                priority=priority,
                status=status
            )
        )

        if not todo:
            logger.warning(f"MCP Tool: update_todo - todo {todo_id} not found for user {user_id}")
            return {
                "success": False,
                "todo": None,
                "error": "Todo not found. It may have been deleted."
            }

        logger.info(f"MCP Tool: update_todo updated todo {todo_id} for user {user_id}")

        return {
            "success": True,
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "description": todo.description,
                "priority": todo.priority,
                "status": todo.status,
                "completed": todo.completed,
                "updated_at": todo.updated_at.isoformat()
            },
            "error": None
        }
    except ValueError as e:
        logger.warning(f"MCP Tool: update_todo validation error for user {user_id}: {str(e)}")
        return {
            "success": False,
            "todo": None,
            "error": f"Failed to update todo. {str(e)}"
        }
    except Exception as e:
        logger.error(f"MCP Tool: update_todo failed for user {user_id}: {str(e)}")
        return {
            "success": False,
            "todo": None,
            "error": "Failed to update todo. Please try again."
        }


# Gemini function declaration for update_todo
UPDATE_TODO_FUNCTION = {
    "name": "update_todo",
    "description": "Update a todo's details (title, description, priority, or status). Use this when the user wants to change, edit, or modify a task.",
    "parameters": {
        "type": "object",
        "properties": {
            "todo_id": {
                "type": "integer",
                "description": "The ID of the todo to update (required)"
            },
            "title": {
                "type": "string",
                "description": "New title for the todo (optional)"
            },
            "description": {
                "type": "string",
                "description": "New description for the todo (optional)"
            },
            "priority": {
                "type": "string",
                "enum": ["low", "medium", "high"],
                "description": "New priority level (optional)"
            },
            "status": {
                "type": "string",
                "enum": ["not_started", "in_progress", "completed"],
                "description": "New status (optional)"
            }
        },
        "required": ["todo_id"]
    }
}


async def complete_todo(
    session: AsyncSession,
    todo_id: int,
    user_id: str,
    completed: bool
) -> Dict[str, Any]:
    """
    Mark a todo as complete or incomplete.

    This tool is called by the AI agent when the user wants to mark a task as done or finished.

    Args:
        session: Database session
        todo_id: ID of the todo to mark complete/incomplete
        user_id: User ID from authenticated context (injected by agent service)
        completed: True to mark as complete, False to mark as incomplete

    Returns:
        dict: {"success": bool, "todo": dict | None, "error": str | None}
    """
    try:
        logger.info(f"MCP Tool: complete_todo called for user {user_id}, todo {todo_id}, completed={completed}")

        # Update completion status using existing service
        todo = await TodoService.update_todo_completion(
            session,
            todo_id,
            user_id,
            completed
        )

        if not todo:
            logger.warning(f"MCP Tool: complete_todo - todo {todo_id} not found for user {user_id}")
            return {
                "success": False,
                "todo": None,
                "error": "Todo not found. It may have been deleted."
            }

        logger.info(f"MCP Tool: complete_todo updated todo {todo_id} for user {user_id}")

        return {
            "success": True,
            "todo": {
                "id": todo.id,
                "title": todo.title,
                "completed": todo.completed,
                "updated_at": todo.updated_at.isoformat()
            },
            "error": None
        }
    except Exception as e:
        logger.error(f"MCP Tool: complete_todo failed for user {user_id}: {str(e)}")
        return {
            "success": False,
            "todo": None,
            "error": "Failed to update todo. Please try again."
        }


# Gemini function declaration for complete_todo
COMPLETE_TODO_FUNCTION = {
    "name": "complete_todo",
    "description": "Mark a todo as complete or incomplete. Use this when the user wants to mark a task as done, finished, or check it off.",
    "parameters": {
        "type": "object",
        "properties": {
            "todo_id": {
                "type": "integer",
                "description": "The ID of the todo to mark complete/incomplete (required)"
            },
            "completed": {
                "type": "boolean",
                "description": "True to mark as complete, false to mark as incomplete (required)"
            }
        },
        "required": ["todo_id", "completed"]
    }
}


async def delete_todo(
    session: AsyncSession,
    todo_id: int,
    user_id: str
) -> Dict[str, Any]:
    """
    Permanently delete a todo.

    This tool is called by the AI agent when the user wants to remove, delete, or cancel a task.

    Args:
        session: Database session
        todo_id: ID of the todo to delete
        user_id: User ID from authenticated context (injected by agent service)

    Returns:
        dict: {"success": bool, "message": str | None, "error": str | None}
    """
    try:
        logger.info(f"MCP Tool: delete_todo called for user {user_id}, todo {todo_id}")

        # Delete todo using existing service
        deleted = await TodoService.delete_todo(session, todo_id, user_id)

        if not deleted:
            logger.warning(f"MCP Tool: delete_todo - todo {todo_id} not found for user {user_id}")
            return {
                "success": False,
                "message": None,
                "error": "Todo not found. It may have already been deleted."
            }

        logger.info(f"MCP Tool: delete_todo deleted todo {todo_id} for user {user_id}")

        return {
            "success": True,
            "message": "Todo deleted successfully",
            "error": None
        }
    except Exception as e:
        logger.error(f"MCP Tool: delete_todo failed for user {user_id}: {str(e)}")
        return {
            "success": False,
            "message": None,
            "error": "Failed to delete todo. Please try again."
        }


# Gemini function declaration for delete_todo
DELETE_TODO_FUNCTION = {
    "name": "delete_todo",
    "description": "Permanently delete a todo. Use this when the user wants to remove, delete, or cancel a task.",
    "parameters": {
        "type": "object",
        "properties": {
            "todo_id": {
                "type": "integer",
                "description": "The ID of the todo to delete (required)"
            }
        },
        "required": ["todo_id"]
    }
}


# MCP Tool Registry - All available tools for Gemini agent
MCP_TOOLS = [
    ADD_TODO_FUNCTION,
    LIST_TODOS_FUNCTION,
    UPDATE_TODO_FUNCTION,
    COMPLETE_TODO_FUNCTION,
    DELETE_TODO_FUNCTION
]


# Tool execution mapping
TOOL_FUNCTIONS = {
    "add_todo": add_todo,
    "list_todos": list_todos,
    "update_todo": update_todo,
    "complete_todo": complete_todo,
    "delete_todo": delete_todo
}


async def execute_tool(
    tool_name: str,
    tool_params: Dict[str, Any],
    session: AsyncSession,
    user_id: str
) -> Dict[str, Any]:
    """
    Execute an MCP tool with user context injection.

    This function wraps tool execution to inject the authenticated user_id
    for security and data isolation.

    Args:
        tool_name: Name of the tool to execute
        tool_params: Parameters for the tool (from Gemini)
        session: Database session
        user_id: Authenticated user ID (from JWT token)

    Returns:
        dict: Tool execution result
    """
    if tool_name not in TOOL_FUNCTIONS:
        logger.error(f"Unknown tool requested: {tool_name}")
        return {
            "success": False,
            "error": f"Unknown tool: {tool_name}"
        }

    # Inject user_id and session into tool parameters
    tool_params["user_id"] = user_id
    tool_params["session"] = session

    # Execute the tool
    tool_func = TOOL_FUNCTIONS[tool_name]
    result = await tool_func(**tool_params)

    return result

