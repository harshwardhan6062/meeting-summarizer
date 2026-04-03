#!/usr/bin/env python3
"""
Cross-platform daemon runner for meeting-digest scheduler.
Handles background process management for different operating systems.
"""

import os
import sys
import time
import subprocess
import signal
import platform
from pathlib import Path


class DaemonManager:
    def __init__(self):
        self.system = platform.system().lower()
        self.project_dir = Path(__file__).parent.absolute()
        self.scheduler_script = self.project_dir / "scheduler.py"
        self.log_file = self.project_dir / "meeting-digest.log"
        self.pid_file = self.project_dir / "meeting-digest.pid"
    
    def is_running(self) -> bool:
        """Check if the scheduler is already running."""
        if not self.pid_file.exists():
            return False
        
        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            # Check if process is still running
            if self.system == "windows":
                result = subprocess.run(
                    f'tasklist /FI "PID eq {pid}"',
                    shell=True, capture_output=True, text=True
                )
                return str(pid) in result.stdout
            else:
                try:
                    os.kill(pid, 0)  # Signal 0 just checks if process exists
                    return True
                except OSError:
                    return False
        except (ValueError, FileNotFoundError):
            return False
    
    def start(self):
        """Start the scheduler daemon."""
        if self.is_running():
            print("❌ Meeting Digest Scheduler is already running!")
            print(f"   PID file: {self.pid_file}")
            return False
        
        print("🚀 Starting Meeting Digest Scheduler as daemon...")
        print(f"📁 Project directory: {self.project_dir}")
        print(f"📄 Log file: {self.log_file}")
        
        try:
            if self.system == "windows":
                self._start_windows()
            else:
                self._start_unix()
            
            # Give it a moment to start
            time.sleep(2)
            
            if self.is_running():
                print("✅ Scheduler started successfully!")
                print(f"📊 Check logs: tail -f {self.log_file}")
                return True
            else:
                print("❌ Failed to start scheduler")
                return False
                
        except Exception as e:
            print(f"❌ Error starting daemon: {e}")
            return False
    
    def _start_unix(self):
        """Start daemon on Unix-like systems (macOS, Linux)."""
        # Use nohup to run in background
        with open(self.log_file, 'a') as log:
            process = subprocess.Popen(
                [sys.executable, str(self.scheduler_script)],
                stdout=log,
                stderr=log,
                cwd=str(self.project_dir),
                preexec_fn=os.setsid  # Create new process group
            )
        
        # Save PID
        with open(self.pid_file, 'w') as f:
            f.write(str(process.pid))
    
    def _start_windows(self):
        """Start daemon on Windows."""
        # Use CREATE_NEW_PROCESS_GROUP to detach from console
        process = subprocess.Popen(
            [sys.executable, str(self.scheduler_script)],
            stdout=open(self.log_file, 'a'),
            stderr=subprocess.STDOUT,
            cwd=str(self.project_dir),
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        )
        
        # Save PID
        with open(self.pid_file, 'w') as f:
            f.write(str(process.pid))
    
    def stop(self):
        """Stop the scheduler daemon."""
        if not self.is_running():
            print("ℹ️  Meeting Digest Scheduler is not running")
            return True
        
        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            print(f"🛑 Stopping scheduler (PID: {pid})...")
            
            if self.system == "windows":
                subprocess.run(f"taskkill /PID {pid} /F", shell=True)
            else:
                os.kill(pid, signal.SIGTERM)
                
                # Wait for graceful shutdown
                for _ in range(10):
                    try:
                        os.kill(pid, 0)
                        time.sleep(1)
                    except OSError:
                        break
                else:
                    # Force kill if it didn't stop gracefully
                    os.kill(pid, signal.SIGKILL)
            
            # Clean up PID file
            self.pid_file.unlink(missing_ok=True)
            print("✅ Scheduler stopped successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error stopping daemon: {e}")
            self.pid_file.unlink(missing_ok=True)  # Clean up anyway
            return False
    
    def status(self):
        """Show scheduler status."""
        if self.is_running():
            with open(self.pid_file, 'r') as f:
                pid = f.read().strip()
            print(f"✅ Meeting Digest Scheduler is running (PID: {pid})")
            print(f"📄 Log file: {self.log_file}")
            if self.log_file.exists():
                print("📊 Recent log entries:")
                with open(self.log_file, 'r') as f:
                    lines = f.readlines()
                    for line in lines[-5:]:  # Show last 5 lines
                        print(f"   {line.rstrip()}")
        else:
            print("❌ Meeting Digest Scheduler is not running")


def main():
    """Main CLI interface."""
    if len(sys.argv) < 2:
        print("Meeting Digest Daemon Manager")
        print("=" * 30)
        print("Usage:")
        print("  python run_daemon.py start   - Start the scheduler daemon")
        print("  python run_daemon.py stop    - Stop the scheduler daemon") 
        print("  python run_daemon.py status  - Check scheduler status")
        print("  python run_daemon.py restart - Restart the scheduler")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    daemon = DaemonManager()
    
    if command == "start":
        daemon.start()
    elif command == "stop":
        daemon.stop()
    elif command == "status":
        daemon.status()
    elif command == "restart":
        print("🔄 Restarting scheduler...")
        daemon.stop()
        time.sleep(2)
        daemon.start()
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()