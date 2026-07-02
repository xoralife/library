#!/bin/bash
# ============================================================================
# Library Management System - Development Startup Script
# ============================================================================
# This script sets up and starts the development server
# ============================================================================

set -e  # Exit on error

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║   Library Management System - Development Startup             ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
    echo "✓ Virtual environment created"
    echo ""
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate || . venv/Scripts/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "📚 Installing dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found!"
    echo "📋 Copying .env.example to .env..."
    cp .env.example .env
    echo "✓ .env file created from template"
    echo "⚡ IMPORTANT: Update .env with your database credentials!"
    echo ""
fi

# Display startup information
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                   Startup Information                         ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "🔗 API URL:          http://localhost:8000"
echo "📖 Swagger Docs:     http://localhost:8000/docs"
echo "📄 ReDoc:            http://localhost:8000/redoc"
echo ""
echo "📝 Configuration:"
echo "   - Environment file: .env"
echo "   - Database: Check DATABASE_URL in .env"
echo ""
echo "🚀 Starting development server..."
echo ""

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
