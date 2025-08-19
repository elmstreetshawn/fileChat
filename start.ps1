# Quick start script for PDF ChatBot (Flask + PyWebView)
# Activates virtual environment and starts the desktop application

Write-Host "🚀 Starting PDF ChatBot Desktop Application..." -ForegroundColor Green

# Check if virtual environment exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    # Activate virtual environment
    Write-Host "🔧 Activating virtual environment..." -ForegroundColor Blue
    & ".\.venv\Scripts\Activate.ps1"
    
    # Start the desktop application
    Write-Host "📄 Starting PDF ChatBot (Flask + PyWebView)..." -ForegroundColor Blue
    Write-Host "🤖 Backend: Flask + ChromaDB" -ForegroundColor Cyan
    Write-Host "🖥️  Frontend: PyWebView Desktop App" -ForegroundColor Cyan
    python app.py
} else {
    Write-Host "❌ Virtual environment not found." -ForegroundColor Red
    Write-Host "Please run setup.ps1 first to install dependencies." -ForegroundColor Yellow
}
