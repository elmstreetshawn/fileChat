# PDF ChatBot Setup Script for Windows (Streamlined Version)
# Flask Backend + PyWebView Frontend + ChromaDB

Write-Host "🚀 Setting up PDF ChatBot (Streamlined)..." -ForegroundColor Green

# Check if Python is installed
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Found Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.8+ first." -ForegroundColor Red
    Write-Host "Download from: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# Create virtual environment
Write-Host "📦 Creating virtual environment (.venv)..." -ForegroundColor Blue
python -m venv .venv

# Activate virtual environment
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Blue
& ".\.venv\Scripts\Activate.ps1"

# Install Python packages
Write-Host "📚 Installing Python packages..." -ForegroundColor Blue
pip install --upgrade pip
pip install -r requirements.txt

# Check for Tesseract
$tesseractPath = "C:\Program Files\Tesseract-OCR\tesseract.exe"
if (Test-Path $tesseractPath) {
    Write-Host "✅ Tesseract OCR found" -ForegroundColor Green
} else {
    Write-Host "⚠️  Tesseract OCR not found" -ForegroundColor Yellow
    Write-Host "Please install Tesseract manually:" -ForegroundColor Yellow
    Write-Host "1. Download from: https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor Yellow
    Write-Host "2. Install to: C:\Program Files\Tesseract-OCR\" -ForegroundColor Yellow
    Write-Host "3. Restart this script" -ForegroundColor Yellow
    
    # Optionally try to download and install automatically
    $response = Read-Host "Would you like to download Tesseract installer? (y/n)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "📥 Downloading Tesseract installer..." -ForegroundColor Blue
        $url = "https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-5.3.1.20230401.exe"
        $output = "tesseract-installer.exe"
        
        try {
            Invoke-WebRequest -Uri $url -OutFile $output
            Write-Host "📁 Starting Tesseract installer..." -ForegroundColor Blue
            Start-Process -FilePath $output -Wait
            Write-Host "✅ Please complete the Tesseract installation" -ForegroundColor Green
        } catch {
            Write-Host "❌ Failed to download Tesseract. Please install manually." -ForegroundColor Red
        }
    }
}

# Test setup
Write-Host "🧪 Testing setup..." -ForegroundColor Blue
python test_setup.py

Write-Host ""
Write-Host "🎉 Setup complete!" -ForegroundColor Green
Write-Host "Architecture:" -ForegroundColor Yellow
Write-Host "  🔧 Backend: Flask + ChromaDB" -ForegroundColor Yellow
Write-Host "  🖥️  Frontend: PyWebView Desktop App" -ForegroundColor Yellow
Write-Host "  🤖 AI: Local models (offline)" -ForegroundColor Yellow
Write-Host ""
Write-Host "To start the application:" -ForegroundColor Cyan
Write-Host "  Desktop App: .\start.ps1" -ForegroundColor Cyan
Write-Host "  Web Interface: .\start-web.ps1" -ForegroundColor Cyan
