#!/bin/bash

# Meeting Digest Scheduler - Start Script for macOS/Linux
# Simple wrapper to start the daemon with proper environment

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Meeting Digest Scheduler"
echo "======================="

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ No .env file found!"
    echo "📋 Please copy .env.example to .env and configure your settings"
    echo "   cp .env.example .env"
    echo "   nano .env  # or use your preferred editor"
    exit 1
fi

# Check if Python dependencies are installed
if ! python3 -c "import schedule, dotenv" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip3 install -r requirements.txt
fi

# Check if already running
if [ -f "meeting-digest.pid" ]; then
    PID=$(cat meeting-digest.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "✅ Scheduler is already running (PID: $PID)"
        echo "🔍 Use 'python3 run_daemon.py status' to check details"
        exit 0
    else
        echo "🧹 Cleaning up stale PID file..."
        rm -f meeting-digest.pid
    fi
fi

echo "🚀 Starting Meeting Digest Scheduler..."
python3 run_daemon.py start

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Scheduler started successfully!"
    echo "🎯 Daily digest will run at the time specified in your .env file"
    echo "📊 Monitor logs: tail -f meeting-digest.log"
    echo "🛑 Stop with: python3 run_daemon.py stop"
else
    echo ""
    echo "❌ Failed to start scheduler"
    echo "📋 Check your .env configuration and try again"
    exit 1
fi