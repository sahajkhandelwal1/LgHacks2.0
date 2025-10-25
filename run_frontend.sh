#!/bin/bash

# Pharos Frontend Startup Script
# Starts the Next.js frontend development server

echo "🎨 Starting Pharos Frontend..."

# Check if frontend directory exists
if [ ! -d "frontend" ]; then
    echo "❌ Frontend directory not found. Please run setup first."
    exit 1
fi

# Navigate to frontend directory
cd frontend

# Check if pnpm is installed
if ! command -v pnpm &> /dev/null; then
    echo "📦 Installing pnpm..."
    npm install -g pnpm
fi

# Check if node_modules exists, if not install dependencies
if [ ! -d "node_modules" ]; then
    echo "📥 Installing frontend dependencies..."
    pnpm install
fi

# Start the Next.js development server
echo "🌐 Starting Next.js development server on http://localhost:3000"
echo "🛑 Press Ctrl+C to stop the server"
echo ""

pnpm dev
