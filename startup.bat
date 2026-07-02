@echo off
REM ============================================================================
REM Library Management System - Development Startup Script (Windows)
REM ============================================================================
REM This script sets up and starts the development server
REM ============================================================================

setlocal enabledelayedexpansion

cls
echo.
echo ╔════════════════════════════════════════════════════════════════╗
echo ║   Library Management System - Development Startup             ║
echo ╚════════════════════════════════════════════════════════════════╝
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
    echo ✓ Virtual environment created
    echo.
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat
echo ✓ Virtual environment activated
echo.

REM Install dependencies
echo 📚 Installing dependencies...
pip install -q -r requirements.txt
echo ✓ Dependencies installed
echo.

REM Check if .env file exists
if not exist ".env" (
    echo ⚠️  .env file not found!
    echo 📋 Copying .env.example to .env...
    copy .env.example .env
    echo ✓ .env file created from template
    echo ⚡ IMPORTANT: Update .env with your database credentials!
    echo.
)

REM Display startup information
echo.
echo ╔════════════════════════════════════════════════════════════════╗
echo ║                   Startup Information                         ║
echo ╚════════════════════════════════════════════════════════════════╝
echo.
echo 🔗 API URL:          http://localhost:8000
echo 📖 Swagger Docs:     http://localhost:8000/docs
echo 📄 ReDoc:            http://localhost:8000/redoc
echo.
echo 📝 Configuration:
echo    - Environment file: .env
echo    - Database: Check DATABASE_URL in .env
echo.
echo 🚀 Starting development server...
echo.

REM Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
