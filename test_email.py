#!/usr/bin/env python3
"""
Test script to verify email functionality with mock data.
"""

import asyncio
import os
from datetime import date, datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# Import after loading env
from src.models import CanonicalMeeting, ActionItem, Source
from src.delivery.email import EmailDelivery


async def test_email_delivery():
    print("🧪 Testing Email Delivery with Mock Data")
    print("=" * 50)
    
    # Create mock meeting data
    mock_meeting = CanonicalMeeting(
        title="Team Standup - Product Roadmap",
        start_time=datetime(2025, 1, 24, 10, 0),
        duration_minutes=30,
        participants=["Harshwardhan Koushik", "Alice Johnson", "Bob Smith"],
        sources=[Source.GRANOLA],
        transcript="Alice: Good morning everyone. Let's start with updates.\nHarshwardhan: I completed the API integration yesterday. Need to deploy it by Monday.\nBob: The frontend is ready for testing. Can we schedule a demo?",
        discussion_points=[
            "API integration completed successfully",
            "Frontend ready for testing phase", 
            "Demo scheduled for next week",
            "Deployment timeline confirmed for Monday"
        ]
    )
    
    # Add mock action items
    mock_meeting.action_items = [
        ActionItem(
            description="Deploy API integration to production",
            assignee="Harshwardhan Koushik",
            deadline="Monday, January 27th",
            source_meeting="Team Standup - Product Roadmap",
            priority="high"
        ),
        ActionItem(
            description="Schedule demo session with stakeholders",
            assignee="Harshwardhan Koushik", 
            deadline="By end of week",
            source_meeting="Team Standup - Product Roadmap",
            priority="medium"
        )
    ]
    
    print("📋 Mock data created:")
    print(f"   Meeting: {mock_meeting.title}")
    print(f"   Duration: {mock_meeting.duration_minutes} min")
    print(f"   Participants: {len(mock_meeting.participants)}")
    print(f"   Action items: {len(mock_meeting.action_items)}")
    print(f"   Discussion points: {len(mock_meeting.discussion_points)}")
    
    # Test email delivery
    print("\n📧 Sending test email...")
    email_delivery = EmailDelivery()
    
    try:
        await email_delivery.send_digest([mock_meeting], date(2025, 1, 24))
        print("✅ Email test completed successfully!")
    except Exception as e:
        print(f"❌ Email test failed: {e}")


if __name__ == "__main__":
    asyncio.run(test_email_delivery())