# Start Flask backend only (for web browser access)
# Useful for development or if you prefer browser interface

Write-Host "🚀 Starting PDF ChatBot Flask Backend..." -ForegroundColor Green

# Check if virtual environment exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    # Activate virtual environment
    Write-Host "🔧 Activating virtual environment..." -ForegroundColor Blue
    & ".\.venv\Scripts\Activate.ps1"
    
    # Start Flask backend
    Write-Host "📄 Starting Flask backend..." -ForegroundColor Blue
    Write-Host "🌐 Access at: http://localhost:5000" -ForegroundColor Cyan
    Write-Host "🤖 Backend: Flask + ChromaDB" -ForegroundColor Cyan
    Write-Host "💡 Tip: Use start.ps1 for desktop app instead" -ForegroundColor Yellow
    python backend.py
} else {
    Write-Host "❌ Virtual environment not found." -ForegroundColor Red
    Write-Host "Please run setup.ps1 first to install dependencies." -ForegroundColor Yellow
}
