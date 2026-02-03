"""Tests for the Ollama client."""

import pytest
from src.ollama_client import OllamaCodeClient, CodeContext, CodeTask


class TestCodeContext:
    """Tests for CodeContext dataclass."""

    def test_minimal_context(self):
        """Test creating context with minimal parameters."""
        context = CodeContext(code="print('hello')")
        assert context.code == "print('hello')"
        assert context.language == "python"
        assert context.file_path is None

    def test_full_context(self):
        """Test creating context with all parameters."""
        context = CodeContext(
            code="def foo(): pass",
            language="python",
            file_path="test.py",
            cursor_position=10,
            selection_start=0,
            selection_end=15,
            additional_context="This is a test",
        )
        assert context.file_path == "test.py"
        assert context.cursor_position == 10


class TestCodeTask:
    """Tests for CodeTask enum."""

    def test_all_tasks_have_prompts(self):
        """Verify all tasks have corresponding system prompts."""
        for task in CodeTask:
            assert task in OllamaCodeClient.SYSTEM_PROMPTS


class TestOllamaCodeClient:
    """Tests for OllamaCodeClient."""

    def test_default_initialization(self):
        """Test client initializes with default settings."""
        client = OllamaCodeClient()
        assert client.host == "http://localhost:11434"

    def test_custom_initialization(self):
        """Test client initializes with custom settings."""
        client = OllamaCodeClient(host="http://custom:11434", model="custom-model")
        assert client.host == "http://custom:11434"
        assert client.model == "custom-model"

    def test_build_prompt_basic(self):
        """Test prompt building with basic context."""
        client = OllamaCodeClient()
        context = CodeContext(code="x = 1")
        prompt = client._build_prompt(CodeTask.EXPLAIN, context)

        assert "Language: python" in prompt
        assert "x = 1" in prompt

    def test_build_prompt_with_file_path(self):
        """Test prompt building includes file path."""
        client = OllamaCodeClient()
        context = CodeContext(code="x = 1", file_path="main.py")
        prompt = client._build_prompt(CodeTask.EXPLAIN, context)

        assert "File: main.py" in prompt


# Integration tests (require running Ollama)
@pytest.mark.integration
class TestOllamaIntegration:
    """Integration tests requiring a running Ollama instance."""

    @pytest.fixture
    def client(self):
        """Create a client for testing."""
        return OllamaCodeClient()

    def test_list_models(self, client):
        """Test listing available models."""
        models = client.list_models()
        assert isinstance(models, list)

    @pytest.mark.asyncio
    async def test_explain_simple_code(self, client):
        """Test explaining simple code."""
        context = CodeContext(code="print('Hello, World!')")
        result = await client.explain_code(context)
        assert len(result) > 0
        assert "print" in result.lower() or "hello" in result.lower()
