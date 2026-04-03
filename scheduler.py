#!/usr/bin/env python3
"""
Local scheduler for meeting-digest application.
Runs as a daemon and triggers daily digest generation at specified time.
"""

import asyncio
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import schedule
from dotenv import load_dotenv

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))
from src.main import main as run_digest


class MeetingDigestScheduler:
    def __init__(self):
        self.running = True
        self.load_environment()
        self.setup_signal_handlers()
        
        # Get scheduling configuration
        self.digest_time = os.getenv("DIGEST_TIME", "18:00")
        self.timezone_name = os.getenv("TIMEZONE", "")
        
        print(f"🕐 Scheduled daily digest at {self.digest_time}")
        if self.timezone_name:
            print(f"🌍 Timezone: {self.timezone_name}")
        else:
            print("🌍 Using system timezone")
    
    def load_environment(self):
        """Load environment variables from .env file."""
        env_path = Path(__file__).parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
            print(f"✅ Loaded environment from {env_path}")
        else:
            print("⚠️  No .env file found. Please copy .env.example to .env and configure.")
            sys.exit(1)
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print(f"\n🛑 Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def run_digest_job(self):
        """Run the meeting digest generation."""
        print(f"\n🚀 Triggering scheduled digest at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        try:
            # Clear any existing TARGET_DATE to ensure we process today
            if "TARGET_DATE" in os.environ:
                del os.environ["TARGET_DATE"]
            
            # Run the digest
            asyncio.run(run_digest())
            print(f"✅ Scheduled digest completed at {datetime.now().strftime('%H:%M:%S')}")
        except Exception as e:
            print(f"❌ Error in scheduled digest: {e}")
    
    def validate_time_format(self, time_str: str) -> bool:
        """Validate time format (HH:MM)."""
        try:
            datetime.strptime(time_str, "%H:%M")
            return True
        except ValueError:
            return False
    
    def start(self):
        """Start the scheduler daemon."""
        if not self.validate_time_format(self.digest_time):
            print(f"❌ Invalid time format '{self.digest_time}'. Expected HH:MM (e.g., 18:00)")
            sys.exit(1)
        
        # Schedule the daily job
        schedule.every().day.at(self.digest_time).do(self.run_digest_job)
        
        print(f"🤖 Meeting Digest Scheduler started")
        print(f"📅 Will run daily at {self.digest_time}")
        print("🔄 Press Ctrl+C to stop")
        
        # Calculate time until next run
        next_run = schedule.next_run()
        if next_run:
            time_until = next_run - datetime.now()
            hours, remainder = divmod(int(time_until.total_seconds()), 3600)
            minutes, _ = divmod(remainder, 60)
            print(f"⏰ Next run in {hours}h {minutes}m")
        
        print("-" * 50)
        
        # Main scheduler loop
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Scheduler error: {e}")
                time.sleep(60)
        
        print("👋 Meeting Digest Scheduler stopped")


def main():
    """Main entry point for the scheduler."""
    print("Meeting Digest - Local Scheduler")
    print("=" * 40)
    
    scheduler = MeetingDigestScheduler()
    scheduler.start()


if __name__ == "__main__":
    main()