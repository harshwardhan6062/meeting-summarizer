@echo off
REM Meeting Digest Scheduler - Start Script for Windows
REM Simple wrapper to start the daemon with proper environment

cd /d "%~dp0"

echo Meeting Digest Scheduler
echo =======================

REM Check if .env file exists
if not exist ".env" (
    echo ❌ No .env file found!
    echo 📋 Please copy .env.example to .env and configure your settings
    echo    copy .env.example .env
    echo    notepad .env
    pause
    exit /b 1
)

REM Check if Python dependencies are installed
python -c "import schedule, dotenv" 2>nul
if errorlevel 1 (
    echo 📦 Installing dependencies...
    pip install -r requirements.txt
)

REM Check if already running
if exist "meeting-digest.pid" (
    set /p PID=<meeting-digest.pid
    tasklist /FI "PID eq %PID%" 2>nul | find "%PID%" >nul
    if not errorlevel 1 (
        echo ✅ Scheduler is already running ^(PID: %PID%^)
        echo 🔍 Use 'python run_daemon.py status' to check details
        pause
        exit /b 0
    ) else (
        echo 🧹 Cleaning up stale PID file...
        del meeting-digest.pid
    )
)

echo 🚀 Starting Meeting Digest Scheduler...
python run_daemon.py start

if %errorlevel% equ 0 (
    echo.
    echo ✅ Scheduler started successfully!
    echo 🎯 Daily digest will run at the time specified in your .env file
    echo 📊 Monitor logs: type meeting-digest.log
    echo 🛑 Stop with: python run_daemon.py stop
) else (
    echo.
    echo ❌ Failed to start scheduler
    echo 📋 Check your .env configuration and try again
    pause
    exit /b 1
)

pause