# PowerShell script to start Ollama Code Assistant
# Run: .\start_app.ps1

Write-Host "🚀 Starting Ollama Code Assistant..." -ForegroundColor Cyan
Write-Host ""

# Check if Ollama is running
try {
    $null = ollama list 2>$null
    Write-Host "✅ Ollama is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Ollama is not running!" -ForegroundColor Red
    Write-Host "Please start Ollama first." -ForegroundColor Yellow
    exit 1
}

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

# Start FastAPI in a new window
Write-Host "Starting FastAPI server on http://127.0.0.1:8000" -ForegroundColor Yellow
Start-Process -FilePath "uv" -ArgumentList "run", "python", "-m", "src.api" -WindowStyle Normal

# Wait for API to start
Write-Host "Waiting for API to start..." -ForegroundColor Gray
Start-Sleep -Seconds 3

# Start Streamlit
Write-Host "Starting Streamlit UI on http://localhost:8501" -ForegroundColor Yellow
Write-Host ""
Write-Host "📱 Open your browser at: http://localhost:8501" -ForegroundColor Cyan
Write-Host ""

uv run streamlit run src/streamlit_app.py --server.port 8501
