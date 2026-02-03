"""FastAPI backend for Ollama Code Assistant with rate limiting."""

import time
from collections import defaultdict
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .config import get_settings
from .ollama_client import OllamaCodeClient, CodeContext


# =============================================================================
# RATE LIMITER
# =============================================================================


class RateLimiter:
    """Simple in-memory rate limiter using sliding window."""

    def __init__(
        self,
        requests_per_minute: int = 10,
        requests_per_hour: int = 100,
        cooldown_seconds: int = 60,
    ):
        """Initialize rate limiter.

        Args:
            requests_per_minute: Max requests allowed per minute
            requests_per_hour: Max requests allowed per hour
            cooldown_seconds: Cooldown period when limit is exceeded
        """
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.cooldown_seconds = cooldown_seconds

        # Track requests: {client_ip: [(timestamp, endpoint), ...]}
        self.request_history: dict[str, list[tuple[float, str]]] = defaultdict(list)
        # Track cooldowns: {client_ip: cooldown_end_timestamp}
        self.cooldowns: dict[str, float] = {}

    def _clean_old_requests(self, client_ip: str, current_time: float) -> None:
        """Remove requests older than 1 hour."""
        hour_ago = current_time - 3600
        self.request_history[client_ip] = [
            (ts, ep) for ts, ep in self.request_history[client_ip] if ts > hour_ago
        ]

    def check_rate_limit(self, client_ip: str, endpoint: str) -> dict:
        """Check if request is allowed and return status.

        Args:
            client_ip: Client's IP address
            endpoint: API endpoint being accessed

        Returns:
            Dict with 'allowed', 'remaining', 'reset_in' keys
        """
        current_time = time.time()

        # Check if client is in cooldown
        if client_ip in self.cooldowns:
            if current_time < self.cooldowns[client_ip]:
                wait_time = int(self.cooldowns[client_ip] - current_time)
                return {
                    "allowed": False,
                    "remaining": 0,
                    "reset_in": wait_time,
                    "message": f"Rate limit exceeded. Please wait {wait_time} seconds.",
                }
            else:
                # Cooldown expired
                del self.cooldowns[client_ip]

        # Clean old requests
        self._clean_old_requests(client_ip, current_time)

        # Count requests in last minute and hour
        minute_ago = current_time - 60
        requests_last_minute = sum(
            1 for ts, _ in self.request_history[client_ip] if ts > minute_ago
        )
        requests_last_hour = len(self.request_history[client_ip])

        # Check limits
        if requests_last_minute >= self.requests_per_minute:
            self.cooldowns[client_ip] = current_time + self.cooldown_seconds
            return {
                "allowed": False,
                "remaining": 0,
                "reset_in": self.cooldown_seconds,
                "message": f"Minute limit exceeded ({self.requests_per_minute}/min). Cooldown: {self.cooldown_seconds}s",
            }

        if requests_last_hour >= self.requests_per_hour:
            wait_time = 3600 - (current_time - self.request_history[client_ip][0][0])
            return {
                "allowed": False,
                "remaining": 0,
                "reset_in": int(wait_time),
                "message": f"Hour limit exceeded ({self.requests_per_hour}/hour). Reset in {int(wait_time)}s",
            }

        # Record this request
        self.request_history[client_ip].append((current_time, endpoint))

        return {
            "allowed": True,
            "remaining_minute": self.requests_per_minute - requests_last_minute - 1,
            "remaining_hour": self.requests_per_hour - requests_last_hour - 1,
            "reset_in": 0,
            "message": "OK",
        }

    def get_client_status(self, client_ip: str) -> dict:
        """Get current rate limit status for a client."""
        current_time = time.time()
        self._clean_old_requests(client_ip, current_time)

        # Check cooldown
        if client_ip in self.cooldowns:
            if current_time < self.cooldowns[client_ip]:
                wait_time = int(self.cooldowns[client_ip] - current_time)
                return {
                    "in_cooldown": True,
                    "cooldown_remaining": wait_time,
                    "requests_last_minute": 0,
                    "requests_last_hour": 0,
                }
            else:
                del self.cooldowns[client_ip]

        minute_ago = current_time - 60
        requests_last_minute = sum(
            1 for ts, _ in self.request_history[client_ip] if ts > minute_ago
        )
        requests_last_hour = len(self.request_history[client_ip])

        return {
            "in_cooldown": False,
            "cooldown_remaining": 0,
            "requests_last_minute": requests_last_minute,
            "requests_last_hour": requests_last_hour,
            "limit_per_minute": self.requests_per_minute,
            "limit_per_hour": self.requests_per_hour,
        }


# =============================================================================
# PYDANTIC MODELS
# =============================================================================


class CodeRequest(BaseModel):
    """Base request model for code operations."""

    code: str = Field(..., description="The code to process")
    file_path: Optional[str] = Field(None, description="Optional file path for context")
    additional_context: Optional[str] = Field(None, description="Additional context")


class CompleteCodeRequest(CodeRequest):
    """Request model for code completion."""

    pass


class RefactorCodeRequest(CodeRequest):
    """Request model for code refactoring."""

    focus: str = Field(
        "all",
        description="Focus area: readability, performance, patterns, or all",
    )


class DebugCodeRequest(CodeRequest):
    """Request model for debugging."""

    error_message: Optional[str] = Field(None, description="Error message if available")
    expected_behavior: Optional[str] = Field(
        None, description="Expected vs actual behavior"
    )


class DocumentCodeRequest(CodeRequest):
    """Request model for documentation generation."""

    style: str = Field("google", description="Docstring style: google, numpy, sphinx")


class GenerateTestsRequest(CodeRequest):
    """Request model for test generation."""

    test_framework: str = Field(
        "pytest", description="Test framework: pytest, unittest"
    )


class ReviewCodeRequest(CodeRequest):
    """Request model for code review."""

    focus_areas: Optional[list[str]] = Field(
        None, description="Focus areas: security, performance, style, bugs"
    )


class ConvertCodeRequest(BaseModel):
    """Request model for code conversion."""

    code: str = Field(..., description="The code to convert")
    source_language: str = Field(..., description="Source programming language")


class SetModelRequest(BaseModel):
    """Request model for setting the active model."""

    model_name: str = Field(..., description="Name of the model to use")


class CodeResponse(BaseModel):
    """Response model for code operations."""

    success: bool
    result: Optional[str] = None
    error: Optional[str] = None
    rate_limit: Optional[dict] = None


# =============================================================================
# FASTAPI APP
# =============================================================================

# Global instances
rate_limiter = RateLimiter(
    requests_per_minute=10,  # 10 requests per minute
    requests_per_hour=100,  # 100 requests per hour
    cooldown_seconds=60,  # 60 second cooldown when exceeded
)

_ollama_client: OllamaCodeClient | None = None


def get_ollama_client() -> OllamaCodeClient:
    """Get or create the Ollama client instance."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaCodeClient()
    return _ollama_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    print("🚀 Ollama Code Assistant API starting...")
    client = get_ollama_client()
    if client.check_model_available():
        print(f"✅ Model '{client.model}' is available")
    else:
        print(
            f"⚠️ Model '{client.model}' not found. Please pull it with: ollama pull {client.model}"
        )
    yield
    # Shutdown
    print("👋 Ollama Code Assistant API shutting down...")


app = FastAPI(
    title="Ollama Code Assistant API",
    description="API for Python code assistance using local Ollama models",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Rate limiting dependency
async def check_rate_limit(request: Request):
    """Dependency to check rate limits."""
    client_ip = request.client.host if request.client else "unknown"
    endpoint = request.url.path

    status = rate_limiter.check_rate_limit(client_ip, endpoint)

    if not status["allowed"]:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "message": status["message"],
                "reset_in": status["reset_in"],
            },
        )

    return status


# =============================================================================
# ENDPOINTS
# =============================================================================


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Ollama Code Assistant API",
        "version": "0.1.0",
        "endpoints": [
            "/complete",
            "/explain",
            "/refactor",
            "/debug",
            "/document",
            "/tests",
            "/review",
            "/convert",
            "/models",
            "/status",
            "/rate-limit",
        ],
    }


@app.get("/status")
async def get_status():
    """Get current server and model status."""
    client = get_ollama_client()
    settings = get_settings()

    return {
        "server": "running",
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


@app.get("/rate-limit")
async def get_rate_limit_status(request: Request):
    """Get current rate limit status for the client."""
    client_ip = request.client.host if request.client else "unknown"
    return rate_limiter.get_client_status(client_ip)


@app.get("/models")
async def list_models():
    """List available Ollama models."""
    client = get_ollama_client()
    models = client.list_models()
    return {"models": models, "current": client.model}


@app.post("/models/set")
async def set_model(
    request: SetModelRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Set the active model."""
    client = get_ollama_client()

    if client.check_model_available(request.model_name):
        client.model = request.model_name
        return {"success": True, "model": request.model_name}
    else:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{request.model_name}' not found. Use /models to see available models.",
        )


@app.post("/complete", response_model=CodeResponse)
async def complete_code(
    request: CompleteCodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Complete code at cursor position."""
    try:
        client = get_ollama_client()
        code = request.code
        cursor_pos = code.find("|CURSOR|") if "|CURSOR|" in code else None
        code = code.replace("|CURSOR|", "")

        context = CodeContext(
            code=code,
            language="python",
            file_path=request.file_path,
            cursor_position=cursor_pos,
            additional_context=request.additional_context,
        )
        result = await client.complete_code(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/explain", response_model=CodeResponse)
async def explain_code(
    request: CodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Explain what code does."""
    try:
        client = get_ollama_client()
        context = CodeContext(
            code=request.code,
            language="python",
            file_path=request.file_path,
            additional_context=request.additional_context,
        )
        result = await client.explain_code(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/refactor", response_model=CodeResponse)
async def refactor_code(
    request: RefactorCodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Refactor code for better quality."""
    try:
        client = get_ollama_client()
        context = CodeContext(
            code=request.code,
            language="python",
            file_path=request.file_path,
            additional_context=f"Focus on: {request.focus}",
        )
        result = await client.refactor_code(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/debug", response_model=CodeResponse)
async def debug_code(
    request: DebugCodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Debug code and find issues."""
    try:
        client = get_ollama_client()
        additional = []
        if request.error_message:
            additional.append(f"Error: {request.error_message}")
        if request.expected_behavior:
            additional.append(f"Expected: {request.expected_behavior}")
        if request.additional_context:
            additional.append(request.additional_context)

        context = CodeContext(
            code=request.code,
            language="python",
            file_path=request.file_path,
            additional_context="\n".join(additional) if additional else None,
        )
        result = await client.debug_code(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/document", response_model=CodeResponse)
async def document_code(
    request: DocumentCodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Generate documentation for code."""
    try:
        client = get_ollama_client()
        context = CodeContext(
            code=request.code,
            language="python",
            file_path=request.file_path,
            additional_context=f"Use {request.style} docstring style",
        )
        result = await client.document_code(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/tests", response_model=CodeResponse)
async def generate_tests(
    request: GenerateTestsRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Generate unit tests for code."""
    try:
        client = get_ollama_client()
        context = CodeContext(
            code=request.code,
            language="python",
            file_path=request.file_path,
            additional_context=f"Use {request.test_framework} testing framework",
        )
        result = await client.generate_tests(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/review", response_model=CodeResponse)
async def review_code(
    request: ReviewCodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Review code and provide feedback."""
    try:
        client = get_ollama_client()
        additional = []
        if request.focus_areas:
            additional.append(f"Focus areas: {', '.join(request.focus_areas)}")
        if request.additional_context:
            additional.append(request.additional_context)

        context = CodeContext(
            code=request.code,
            language="python",
            file_path=request.file_path,
            additional_context="\n".join(additional) if additional else None,
        )
        result = await client.review_code(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


@app.post("/convert", response_model=CodeResponse)
async def convert_to_python(
    request: ConvertCodeRequest,
    rate_status: dict = Depends(check_rate_limit),
):
    """Convert code from another language to Python."""
    try:
        client = get_ollama_client()
        context = CodeContext(
            code=request.code,
            language=request.source_language,
        )
        result = await client.convert_to_python(context)
        return CodeResponse(success=True, result=result, rate_limit=rate_status)
    except Exception as e:
        return CodeResponse(success=False, error=str(e))


# =============================================================================
# RUN SERVER
# =============================================================================


def run_api(host: str = "127.0.0.1", port: int = 8000):
    """Run the FastAPI server."""
    import uvicorn

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_api()
