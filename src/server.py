"""MCP Server for Ollama Code Assistant."""

import asyncio
import json
from typing import Any, Sequence
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    Resource,
    Prompt,
    PromptMessage,
    PromptArgument,
    GetPromptResult,
)

from .config import get_settings
from .ollama_client import OllamaCodeClient, CodeContext, CodeTask


# Initialize the MCP server
settings = get_settings()
server = Server(settings.mcp_server_name)

# Initialize Ollama client (lazy initialization)
_ollama_client: OllamaCodeClient | None = None


def get_ollama_client() -> OllamaCodeClient:
    """Get or create the Ollama client instance."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaCodeClient()
    return _ollama_client


# =============================================================================
# TOOLS
# =============================================================================


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available code assistance tools."""
    return [
        Tool(
            name="complete_code",
            description="Complete Python code at the cursor position. Provides intelligent code completion based on context.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The code to complete (include cursor position marker as |CURSOR|)",
                    },
                    "file_path": {
                        "type": "string",
                        "description": "Optional file path for context",
                    },
                    "additional_context": {
                        "type": "string",
                        "description": "Additional context like imports, related code, etc.",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="explain_code",
            description="Explain what Python code does in detail. Useful for understanding complex code.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to explain",
                    },
                    "file_path": {
                        "type": "string",
                        "description": "Optional file path for context",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="refactor_code",
            description="Refactor Python code to improve quality, readability, and performance.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to refactor",
                    },
                    "focus": {
                        "type": "string",
                        "description": "Specific focus area: readability, performance, patterns, or all",
                        "enum": ["readability", "performance", "patterns", "all"],
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="debug_code",
            description="Analyze Python code for bugs and issues, providing fixes and explanations.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to debug",
                    },
                    "error_message": {
                        "type": "string",
                        "description": "Error message if available",
                    },
                    "expected_behavior": {
                        "type": "string",
                        "description": "Description of expected vs actual behavior",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="document_code",
            description="Generate comprehensive documentation for Python code including docstrings and type hints.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to document",
                    },
                    "style": {
                        "type": "string",
                        "description": "Documentation style",
                        "enum": ["google", "numpy", "sphinx"],
                        "default": "google",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="generate_tests",
            description="Generate pytest unit tests for Python code.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to generate tests for",
                    },
                    "test_framework": {
                        "type": "string",
                        "description": "Test framework to use",
                        "enum": ["pytest", "unittest"],
                        "default": "pytest",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="review_code",
            description="Perform a code review on Python code, identifying issues and suggesting improvements.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The Python code to review",
                    },
                    "focus_areas": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Specific areas to focus on: security, performance, style, bugs",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="convert_to_python",
            description="Convert code from another programming language to Python.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "The code to convert"},
                    "source_language": {
                        "type": "string",
                        "description": "The source programming language",
                    },
                },
                "required": ["code", "source_language"],
            },
        ),
        Tool(
            name="list_models",
            description="List available Ollama models.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="set_model",
            description="Set the model to use for code assistance.",
            inputSchema={
                "type": "object",
                "properties": {
                    "model_name": {
                        "type": "string",
                        "description": "Name of the model to use (e.g., 'qwen2.5-coder:14b')",
                    }
                },
                "required": ["model_name"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> Sequence[TextContent]:
    """Handle tool calls."""
    client = get_ollama_client()

    try:
        if name == "complete_code":
            code = arguments["code"]
            cursor_pos = code.find("|CURSOR|") if "|CURSOR|" in code else None
            code = code.replace("|CURSOR|", "")

            context = CodeContext(
                code=code,
                language="python",
                file_path=arguments.get("file_path"),
                cursor_position=cursor_pos,
                additional_context=arguments.get("additional_context"),
            )
            result = await client.complete_code(context)

        elif name == "explain_code":
            context = CodeContext(
                code=arguments["code"],
                language="python",
                file_path=arguments.get("file_path"),
            )
            result = await client.explain_code(context)

        elif name == "refactor_code":
            focus = arguments.get("focus", "all")
            context = CodeContext(
                code=arguments["code"],
                language="python",
                additional_context=f"Focus on: {focus}",
            )
            result = await client.refactor_code(context)

        elif name == "debug_code":
            additional = []
            if arguments.get("error_message"):
                additional.append(f"Error: {arguments['error_message']}")
            if arguments.get("expected_behavior"):
                additional.append(f"Expected: {arguments['expected_behavior']}")

            context = CodeContext(
                code=arguments["code"],
                language="python",
                additional_context="\n".join(additional) if additional else None,
            )
            result = await client.debug_code(context)

        elif name == "document_code":
            style = arguments.get("style", "google")
            context = CodeContext(
                code=arguments["code"],
                language="python",
                additional_context=f"Use {style} docstring style",
            )
            result = await client.document_code(context)

        elif name == "generate_tests":
            framework = arguments.get("test_framework", "pytest")
            context = CodeContext(
                code=arguments["code"],
                language="python",
                additional_context=f"Use {framework} testing framework",
            )
            result = await client.generate_tests(context)

        elif name == "review_code":
            focus = arguments.get("focus_areas", [])
            context = CodeContext(
                code=arguments["code"],
                language="python",
                additional_context=(
                    f"Focus areas: {', '.join(focus)}" if focus else None
                ),
            )
            result = await client.review_code(context)

        elif name == "convert_to_python":
            context = CodeContext(
                code=arguments["code"], language=arguments["source_language"]
            )
            result = await client.convert_to_python(context)

        elif name == "list_models":
            models = client.list_models()
            result = "Available models:\n"
            for model in models:
                name_str = model.get("name", "unknown")
                size = model.get("size", 0) / (1024**3)  # Convert to GB
                result += f"  - {name_str} ({size:.1f} GB)\n"

        elif name == "set_model":
            model_name = arguments["model_name"]
            if client.check_model_available(model_name):
                client.model = model_name
                result = f"Model set to: {model_name}"
            else:
                result = f"Model '{model_name}' not found. Use list_models to see available models, or pull it with: ollama pull {model_name}"
        else:
            result = f"Unknown tool: {name}"

    except Exception as e:
        result = f"Error executing {name}: {str(e)}"

    return [TextContent(type="text", text=result)]


# =============================================================================
# PROMPTS
# =============================================================================


@server.list_prompts()
async def list_prompts() -> list[Prompt]:
    """List available prompts."""
    return [
        Prompt(
            name="python-assistant",
            description="General Python coding assistant prompt",
            arguments=[
                PromptArgument(
                    name="task",
                    description="The coding task or question",
                    required=True,
                )
            ],
        ),
        Prompt(
            name="code-review-template",
            description="Template for comprehensive code review",
            arguments=[
                PromptArgument(
                    name="code", description="The code to review", required=True
                )
            ],
        ),
        Prompt(
            name="debug-template",
            description="Template for debugging assistance",
            arguments=[
                PromptArgument(
                    name="code", description="The buggy code", required=True
                ),
                PromptArgument(
                    name="error", description="The error message", required=False
                ),
            ],
        ),
    ]


@server.get_prompt()
async def get_prompt(name: str, arguments: dict[str, str] | None) -> GetPromptResult:
    """Get a specific prompt."""
    arguments = arguments or {}

    if name == "python-assistant":
        return GetPromptResult(
            description="Python coding assistant",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(
                        type="text",
                        text=f"""You are an expert Python developer. Help with the following task:

{arguments.get('task', 'No task specified')}

Provide clear, well-documented Python code following best practices.""",
                    ),
                )
            ],
        )

    elif name == "code-review-template":
        return GetPromptResult(
            description="Code review template",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(
                        type="text",
                        text=f"""Please review the following Python code:

```python
{arguments.get('code', '# No code provided')}
```

Provide feedback on:
1. Code quality and readability
2. Potential bugs or issues
3. Performance considerations
4. Security concerns
5. Suggestions for improvement

Rate the overall quality (1-10) and prioritize your feedback.""",
                    ),
                )
            ],
        )

    elif name == "debug-template":
        error_section = ""
        if arguments.get("error"):
            error_section = f"\nError message:\n```\n{arguments['error']}\n```"

        return GetPromptResult(
            description="Debug assistance template",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(
                        type="text",
                        text=f"""I need help debugging this Python code:

```python
{arguments.get('code', '# No code provided')}
```
{error_section}

Please:
1. Identify the bug(s)
2. Explain why the bug occurs
3. Provide the corrected code
4. Suggest how to prevent similar bugs""",
                    ),
                )
            ],
        )

    raise ValueError(f"Unknown prompt: {name}")


# =============================================================================
# RESOURCES
# =============================================================================


@server.list_resources()
async def list_resources() -> list[Resource]:
    """List available resources."""
    return [
        Resource(
            uri="ollama://models",
            name="Available Models",
            description="List of available Ollama models",
            mimeType="application/json",
        ),
        Resource(
            uri="ollama://status",
            name="Server Status",
            description="Current status of the Ollama code assistant",
            mimeType="application/json",
        ),
    ]


@server.read_resource()
async def read_resource(uri: str) -> str:
    """Read a resource."""
    client = get_ollama_client()

    if uri == "ollama://models":
        models = client.list_models()
        return json.dumps({"models": models}, indent=2)

    elif uri == "ollama://status":
        status = {
            "server_name": settings.mcp_server_name,
            "server_version": settings.mcp_server_version,
            "ollama_host": settings.ollama_host,
            "current_model": client.model,
            "model_available": client.check_model_available(),
            "settings": {
                "temperature": settings.model_temperature,
                "top_p": settings.model_top_p,
                "max_tokens": settings.model_max_tokens,
                "context_length": settings.model_context_length,
            },
        }
        return json.dumps(status, indent=2)

    raise ValueError(f"Unknown resource: {uri}")


# =============================================================================
# MAIN
# =============================================================================


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        init_options = server.create_initialization_options()
        await server.run(read_stream, write_stream, init_options)


def run():
    """Entry point for the server."""
    asyncio.run(main())


if __name__ == "__main__":
    run()
