"""Configuration settings for the MCP server."""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Ollama Configuration
    ollama_host: str = Field(
        default="http://localhost:11434", description="Ollama API host URL"
    )
    ollama_model: str = Field(
        default="qwen2.5-coder:14b",
        description="Default model to use for code generation",
    )

    # MCP Server Configuration
    mcp_server_name: str = Field(
        default="ollama-code-assist", description="MCP server name"
    )
    mcp_server_version: str = Field(default="0.1.0", description="MCP server version")

    # Model Parameters
    model_temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="Temperature for generation (lower = more deterministic)",
    )
    model_top_p: float = Field(
        default=0.9, ge=0.0, le=1.0, description="Top-p sampling parameter"
    )
    model_max_tokens: int = Field(
        default=4096, ge=1, description="Maximum tokens to generate"
    )
    model_context_length: int = Field(
        default=8192, ge=1, description="Context window size"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the current settings instance."""
    return settings
