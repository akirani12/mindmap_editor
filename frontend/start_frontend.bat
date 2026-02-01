@echo off
REM Task Breaker Frontend Startup Script for Windows
REM This script installs dependencies and starts the Next.js dev server

echo ========================================
echo   Task Breaker Frontend Startup
echo ========================================
echo.

REM Change to the frontend directory
cd /d "%~dp0"

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js 18 or later from https://nodejs.org/
    pause
    exit /b 1
)

REM Check Node.js version
for /f "tokens=1 delims=v" %%a in ('node --version') do set NODE_VERSION=%%a
echo [INFO] Node.js version: %NODE_VERSION%
echo.

REM Check if node_modules exists
if not exist "node_modules" (
    echo [INFO] Installing dependencies...
    call npm install
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed
    echo.
)

echo ========================================
echo   Starting Next.js Development Server
echo   Frontend URL: http://localhost:3000
echo   Backend URL:  http://localhost:8000
echo ========================================
echo.
echo Make sure the backend server is running!
echo Press Ctrl+C to stop the server
echo.

REM Start the dev server
call npm run dev
