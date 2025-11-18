# PowerShell script to start the backend with OPENAI_API_KEY
# Usage: .\start_backend.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Backend Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if OPENAI_API_KEY is set
if (-not $env:OPENAI_API_KEY) {
    Write-Host "WARNING: OPENAI_API_KEY is not set!" -ForegroundColor Yellow
    Write-Host "Please set it using one of these methods:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Method 1 - Set in this PowerShell session:" -ForegroundColor Green
    Write-Host '  $env:OPENAI_API_KEY = "your-api-key-here"' -ForegroundColor White
    Write-Host ""
    Write-Host "Method 2 - Set permanently (for current user):" -ForegroundColor Green
    Write-Host '  [System.Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "your-api-key-here", "User")' -ForegroundColor White
    Write-Host ""
    Write-Host "Method 3 - Set in this script (edit this file):" -ForegroundColor Green
    Write-Host '  Uncomment and set: $env:OPENAI_API_KEY = "your-api-key-here"' -ForegroundColor White
    Write-Host ""
    Write-Host "Press Ctrl+C to cancel, or Enter to continue without API key..." -ForegroundColor Yellow
    $null = Read-Host
} else {
    Write-Host "OPENAI_API_KEY is set (length: $($env:OPENAI_API_KEY.Length) characters)" -ForegroundColor Green
    Write-Host "First 10 chars: $($env:OPENAI_API_KEY.Substring(0, [Math]::Min(10, $env:OPENAI_API_KEY.Length)))..." -ForegroundColor Gray
}

Write-Host ""
Write-Host "Activating virtual environment..." -ForegroundColor Cyan

# Activate virtual environment
if (Test-Path ".venv\Scripts\Activate.ps1") {
    . .venv\Scripts\Activate.ps1
    Write-Host "Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "Virtual environment not found. Creating one..." -ForegroundColor Yellow
    python -m venv .venv
    . .venv\Scripts\Activate.ps1
    Write-Host "Installing dependencies..." -ForegroundColor Cyan
    pip install -r requirements.txt
}

Write-Host ""
Write-Host "Starting uvicorn server on http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop" -ForegroundColor Gray
Write-Host ""

# Start uvicorn
uvicorn app:app --reload --host 127.0.0.1 --port 8000



