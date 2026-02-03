"""Ollama API client wrapper for code assistance."""

import ollama
from typing import Optional, AsyncGenerator, List, Dict, Any
from dataclasses import dataclass
from enum import Enum

from .config import get_settings


class CodeTask(Enum):
    """Types of code assistance tasks."""

    COMPLETE = "complete"
    EXPLAIN = "explain"
    REFACTOR = "refactor"
    DEBUG = "debug"
    DOCUMENT = "document"
    TEST = "test"
    REVIEW = "review"
    CONVERT = "convert"


@dataclass
class CodeContext:
    """Context information for code assistance."""

    code: str
    language: str = "python"
    file_path: Optional[str] = None
    cursor_position: Optional[int] = None
    selection_start: Optional[int] = None
    selection_end: Optional[int] = None
    additional_context: Optional[str] = None


class OllamaCodeClient:
    """Client for interacting with Ollama for code assistance."""

    SYSTEM_PROMPTS = {
        CodeTask.COMPLETE: """You are an expert Python code completion assistant. 
Complete the code at the cursor position. Only output the completion, no explanations.
Follow Python best practices, PEP 8 style guide, and use type hints where appropriate.""",
        CodeTask.EXPLAIN: """You are an expert Python developer and teacher.
Explain the provided code clearly and concisely. Include:
- What the code does (high-level overview)
- Key components and their purposes
- Any important patterns or techniques used
- Potential issues or improvements""",
        CodeTask.REFACTOR: """You are an expert Python developer focused on code quality.
Refactor the provided code to improve:
- Readability and clarity
- Performance where possible
- Following Python best practices and PEP 8
- Using appropriate design patterns
Explain the changes you made and why.""",
        CodeTask.DEBUG: """You are an expert Python debugger.
Analyze the provided code for bugs and issues. Include:
- Identified bugs and their root causes
- Step-by-step explanation of the problem
- Fixed code with corrections highlighted
- Suggestions to prevent similar bugs""",
        CodeTask.DOCUMENT: """You are an expert technical writer for Python code.
Generate comprehensive documentation including:
- Module/function docstrings (Google style)
- Type hints for all parameters and return values
- Usage examples where appropriate
- Any important notes or warnings""",
        CodeTask.TEST: """You are an expert Python test engineer.
Generate comprehensive unit tests for the provided code using pytest. Include:
- Test cases for normal operation
- Edge cases and boundary conditions
- Error handling tests
- Mocking where appropriate
- Clear test names and docstrings""",
        CodeTask.REVIEW: """You are a senior Python developer performing a code review.
Review the provided code and provide feedback on:
- Code quality and readability
- Potential bugs or issues
- Performance considerations
- Security concerns
- Suggestions for improvement
Rate the overall code quality (1-10) and prioritize your feedback.""",
        CodeTask.CONVERT: """You are an expert programmer skilled in multiple languages.
Convert the provided code to Python while:
- Maintaining the same functionality
- Following Python idioms and best practices
- Using appropriate Python libraries
- Adding type hints and documentation""",
    }

    def __init__(self, host: Optional[str] = None, model: Optional[str] = None):
        """Initialize the Ollama client.

        Args:
            host: Ollama API host URL (defaults to settings)
            model: Model to use (defaults to settings)
        """
        self.settings = get_settings()
        self.host = host or self.settings.ollama_host
        self.model = model or self.settings.ollama_model
        self.client = ollama.Client(host=self.host)

    def _build_prompt(self, task: CodeTask, context: CodeContext) -> str:
        """Build the prompt for a specific task.

        Args:
            task: The type of code task
            context: The code context

        Returns:
            Formatted prompt string
        """
        prompt_parts = []

        # Add language context
        prompt_parts.append(f"Language: {context.language}")

        # Add file path if available
        if context.file_path:
            prompt_parts.append(f"File: {context.file_path}")

        # Add the code
        prompt_parts.append(f"\n```{context.language}\n{context.code}\n```")

        # Add cursor position for completion
        if task == CodeTask.COMPLETE and context.cursor_position is not None:
            prompt_parts.append(f"\nCursor position: {context.cursor_position}")

        # Add additional context if provided
        if context.additional_context:
            prompt_parts.append(f"\nAdditional context:\n{context.additional_context}")

        return "\n".join(prompt_parts)

    async def process_task(
        self, task: CodeTask, context: CodeContext, stream: bool = False
    ) -> str | AsyncGenerator[str, None]:
        """Process a code assistance task.

        Args:
            task: The type of task to perform
            context: The code context
            stream: Whether to stream the response

        Returns:
            The generated response or an async generator for streaming
        """
        system_prompt = self.SYSTEM_PROMPTS[task]
        user_prompt = self._build_prompt(task, context)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        if stream:
            return self._stream_response(messages)
        else:
            return await self._generate_response(messages)

    async def _generate_response(self, messages: List[Dict[str, str]]) -> str:
        """Generate a complete response.

        Args:
            messages: The conversation messages

        Returns:
            The generated text
        """
        response = self.client.chat(
            model=self.model,
            messages=messages,
            options={
                "temperature": self.settings.model_temperature,
                "top_p": self.settings.model_top_p,
                "num_predict": self.settings.model_max_tokens,
                "num_ctx": self.settings.model_context_length,
            },
        )
        return response["message"]["content"]

    async def _stream_response(
        self, messages: List[Dict[str, str]]
    ) -> AsyncGenerator[str, None]:
        """Stream the response token by token.

        Args:
            messages: The conversation messages

        Yields:
            Generated tokens
        """
        stream = self.client.chat(
            model=self.model,
            messages=messages,
            stream=True,
            options={
                "temperature": self.settings.model_temperature,
                "top_p": self.settings.model_top_p,
                "num_predict": self.settings.model_max_tokens,
                "num_ctx": self.settings.model_context_length,
            },
        )

        for chunk in stream:
            if chunk["message"]["content"]:
                yield chunk["message"]["content"]

    async def complete_code(self, context: CodeContext) -> str:
        """Complete code at the cursor position.

        Args:
            context: The code context

        Returns:
            The code completion
        """
        return await self.process_task(CodeTask.COMPLETE, context)

    async def explain_code(self, context: CodeContext) -> str:
        """Explain the provided code.

        Args:
            context: The code context

        Returns:
            The explanation
        """
        return await self.process_task(CodeTask.EXPLAIN, context)

    async def refactor_code(self, context: CodeContext) -> str:
        """Refactor the provided code.

        Args:
            context: The code context

        Returns:
            The refactored code with explanation
        """
        return await self.process_task(CodeTask.REFACTOR, context)

    async def debug_code(self, context: CodeContext) -> str:
        """Debug the provided code.

        Args:
            context: The code context

        Returns:
            Bug analysis and fixes
        """
        return await self.process_task(CodeTask.DEBUG, context)

    async def document_code(self, context: CodeContext) -> str:
        """Generate documentation for the code.

        Args:
            context: The code context

        Returns:
            Documented code
        """
        return await self.process_task(CodeTask.DOCUMENT, context)

    async def generate_tests(self, context: CodeContext) -> str:
        """Generate tests for the code.

        Args:
            context: The code context

        Returns:
            Generated test code
        """
        return await self.process_task(CodeTask.TEST, context)

    async def review_code(self, context: CodeContext) -> str:
        """Review the code.

        Args:
            context: The code context

        Returns:
            Code review feedback
        """
        return await self.process_task(CodeTask.REVIEW, context)

    async def convert_to_python(self, context: CodeContext) -> str:
        """Convert code from another language to Python.

        Args:
            context: The code context (language should be the source language)

        Returns:
            Converted Python code
        """
        return await self.process_task(CodeTask.CONVERT, context)

    def list_models(self) -> List[Dict[str, Any]]:
        """List available Ollama models.

        Returns:
            List of model information dictionaries
        """
        response = self.client.list()
        # Handle new Ollama API structure (ListResponse with models attribute)
        if hasattr(response, "models"):
            return [
                {
                    "name": m.model,
                    "size": m.size,
                    "details": {
                        "parameter_size": (
                            m.details.parameter_size if m.details else None
                        ),
                        "family": m.details.family if m.details else None,
                    },
                }
                for m in response.models
            ]
        # Fallback for older API
        return response.get("models", [])

    def check_model_available(self, model_name: Optional[str] = None) -> bool:
        """Check if a model is available.

        Args:
            model_name: Model to check (defaults to configured model)

        Returns:
            True if model is available
        """
        model_name = model_name or self.model
        models = self.list_models()
        return any(m["name"].startswith(model_name.split(":")[0]) for m in models)

    def pull_model(self, model_name: Optional[str] = None) -> None:
        """Pull a model from Ollama.

        Args:
            model_name: Model to pull (defaults to configured model)
        """
        model_name = model_name or self.model
        self.client.pull(model_name)
