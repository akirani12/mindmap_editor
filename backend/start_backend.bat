@echo off
REM Task Breaker Backend Startup Script for Windows
REM This script sets up the virtual environment and starts the FastAPI server

echo ========================================
echo   Task Breaker Backend Startup
echo ========================================
echo.

REM Change to the backend directory
cd /d "%~dp0"

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.11 or later from https://www.python.org/
    pause
    exit /b 1
)

REM Check if venv exists, create if not
if not exist "venv" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
    echo.
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)

REM Install/update dependencies
echo [INFO] Installing dependencies...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo [OK] Dependencies installed
echo.

REM Check for .env file
if not exist ".env" (
    echo [WARNING] .env file not found
    echo [INFO] Creating .env from template...
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [OK] Created .env file. Please edit it to add your OPENAI_API_KEY
    ) else (
        echo OPENAI_API_KEY=your_api_key_here> .env
        echo CORS_ORIGINS=*>> .env
        echo [OK] Created basic .env file. Please edit it to add your OPENAI_API_KEY
    )
    echo.
)

REM Create data directory if not exists
if not exist "data" (
    mkdir data
    echo [OK] Created data directory
)

echo ========================================
echo   Starting FastAPI Server
echo   API URL: http://localhost:8000
echo   Docs:    http://localhost:8000/docs
echo ========================================
echo.
echo Press Ctrl+C to stop the server
echo.

REM Start the server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

REM Deactivate on exit
deactivate
