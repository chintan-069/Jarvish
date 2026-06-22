<# 
.SYNOPSIS
    JARVIS Launcher for Windows (PowerShell)

.DESCRIPTION
    Starts JARVIS with proper environment setup.

.PARAMETER Mode
    Operating mode: Voice, Text, Single

.PARAMETER Command
    Command to run in Single mode

.PARAMETER Debug
    Enable debug logging

.EXAMPLE
    .\run_jarvis.ps1
    .\run_jarvis.ps1 -Mode Text
    .\run_jarvis.ps1 -Mode Single -Command "open notepad"
    .\run_jarvis.ps1 -Debug
#>

param(
    [ValidateSet('Voice', 'Text', 'Single')]
    [string]$Mode = 'Voice',
    
    [string]$Command = '',
    
    [switch]$Debug
)

# Set execution policy for this session if needed
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force

# Navigate to script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $scriptDir

# Check Python
$python = "python"
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    $python = "python3"
}
if (-not (Get-Command $python -ErrorAction SilentlyContinue)) {
    Write-Error "Python not found. Please install Python 3.10+"
    exit 1
}

# Create venv if needed
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    & $python -m venv .venv
}

# Activate venv
. .\.venv\Scripts\Activate.ps1

# Install dependencies if needed
try {
    python -c "import pyttsx3" 2>$null
} catch {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    Write-Host "Installing PyAudio..." -ForegroundColor Yellow
    pip install pipwin
    pipwin install pyaudio
}

# Create config files if needed
if (-not (Test-Path "config\local.yaml")) {
    Write-Host "Creating config files..." -ForegroundColor Yellow
    Copy-Item "config\local.yaml.example" "config\local.yaml"
    Copy-Item ".env.example" ".env"
    Write-Warning "Please edit .env and add your OpenAI API key!"
    Write-Host "Then run this script again."
    Read-Host "Press Enter to exit"
    exit 1
}

# Check API key
$envContent = Get-Content ".env" -Raw
if (-not ($envContent -match '^OPENAI_API_KEY=sk-')) {
    Write-Warning "OpenAI API key not found in .env"
    Write-Host "You can still run in Text mode without it."
    Write-Host ""
}

# Build arguments
$args = @("--mode", $Mode.ToLower())
if ($Command) { $args += @("--command", $Command) }
if ($Debug) { $args += "--debug" }

Write-Host "Starting JARVIS in $Mode mode..." -ForegroundColor Green
Write-Host "Say 'jarvis' to activate (voice mode) or type 'exit' to quit" -ForegroundColor Cyan
Write-Host ""

# Run JARVIS
python -m jarvis.main @args