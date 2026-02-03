@echo off
echo Starting Ollama Code Assistant...
echo.

REM Check if Ollama is running
ollama list >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Ollama is not running!
    echo Please start Ollama first.
    pause
    exit /b 1
)

echo [OK] Ollama is running

REM Start FastAPI in a new window
echo Starting FastAPI server on http://127.0.0.1:8000
start "Ollama Code API" cmd /k "cd /d %~dp0 && uv run python -m src.api"

REM Wait for API to start
echo Waiting for API to start...
timeout /t 3 /nobreak >nul

REM Start Streamlit
echo Starting Streamlit UI on http://localhost:8501
uv run streamlit run src/streamlit_app.py --server.port 8501

pause
