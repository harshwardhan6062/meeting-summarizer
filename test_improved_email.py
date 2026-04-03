#!/usr/bin/env python3
"""
Test the improved email design with cleaner action items and simplified meeting cards.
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


async def test_improved_email():
    print("🎨 Testing Improved Email Design")
    print("=" * 50)
    
    # Create mock meetings with varied action items
    meetings = []
    
    # Meeting 1: High priority items
    meeting1 = CanonicalMeeting(
        title="Product Strategy Review",
        start_time=datetime(2025, 1, 24, 9, 0),
        duration_minutes=60,
        participants=["Harshwardhan Koushik", "Alice Johnson", "Bob Smith"],
        sources=[Source.GRANOLA, Source.FIREFLIES],
        discussion_points=[
            "Q1 roadmap priorities finalized",
            "New feature specifications approved",
            "Resource allocation for upcoming projects",
            "Customer feedback analysis results"
        ]
    )
    meeting1.action_items = [
        ActionItem(
            description="Complete API security audit by end of week",
            assignee="Harshwardhan Koushik",
            deadline="Friday, January 31st",
            source_meeting="Product Strategy Review",
            priority="high"
        ),
        ActionItem(
            description="Deploy critical security patches immediately",
            assignee="Harshwardhan Koushik", 
            deadline="Today",
            source_meeting="Product Strategy Review",
            priority="high"
        )
    ]
    
    # Meeting 2: Medium priority items
    meeting2 = CanonicalMeeting(
        title="Team Standup - Weekly Sync",
        start_time=datetime(2025, 1, 24, 11, 0),
        duration_minutes=30,
        participants=["Harshwardhan Koushik", "Carol Wilson", "Dave Brown"],
        sources=[Source.GRANOLA],
        discussion_points=[
            "Sprint progress update shared",
            "Blockers identified and solutions discussed",
            "Next week planning session scheduled"
        ]
    )
    meeting2.action_items = [
        ActionItem(
            description="Review pull requests for feature branch",
            assignee="Harshwardhan Koushik",
            deadline="By Tuesday",
            source_meeting="Team Standup - Weekly Sync", 
            priority="medium"
        ),
        ActionItem(
            description="Update project documentation",
            assignee="Harshwardhan Koushik",
            deadline="Next week",
            source_meeting="Team Standup - Weekly Sync",
            priority="medium"
        )
    ]
    
    # Meeting 3: Low priority items
    meeting3 = CanonicalMeeting(
        title="Client Feedback Session",
        start_time=datetime(2025, 1, 24, 14, 0),
        duration_minutes=45,
        participants=["Harshwardhan Koushik", "Client Representative", "Sarah Lee"],
        sources=[Source.FIREFLIES],
        discussion_points=[
            "Positive feedback on recent feature releases",
            "Enhancement requests for next quarter",
            "Integration timeline discussion"
        ]
    )
    meeting3.action_items = [
        ActionItem(
            description="Research enhancement feasibility",
            assignee="Harshwardhan Koushik",
            deadline="Not specified",
            source_meeting="Client Feedback Session",
            priority="low"
        )
    ]
    
    # Meeting 4: No action items (clean meeting)
    meeting4 = CanonicalMeeting(
        title="All-Hands Company Update", 
        start_time=datetime(2025, 1, 24, 16, 0),
        duration_minutes=60,
        participants=["Harshwardhan Koushik", "CEO", "All Team"],
        sources=[Source.GRANOLA],
        discussion_points=[
            "Company quarterly results shared",
            "New team member introductions",
            "Upcoming company events announced"
        ]
    )
    # No action items for this meeting
    
    meetings = [meeting1, meeting2, meeting3, meeting4]
    
    print("📊 Test Data Created:")
    total_actions = sum(len(m.action_items) for m in meetings)
    high_actions = sum(len([a for a in m.action_items if a.priority == "high"]) for m in meetings)
    medium_actions = sum(len([a for a in m.action_items if a.priority == "medium"]) for m in meetings)
    low_actions = sum(len([a for a in m.action_items if a.priority == "low"]) for m in meetings)
    
    print(f"   • {len(meetings)} meetings")
    print(f"   • {total_actions} action items ({high_actions} high, {medium_actions} medium, {low_actions} low)")
    print(f"   • Mixed sources (some merged from both Granola & Fireflies)")
    
    # Send test email
    print(f"\n📧 Sending improved design test email...")
    email_delivery = EmailDelivery()
    
    try:
        await email_delivery.send_digest(meetings, date(2025, 1, 24))
        print("✅ Improved email sent successfully!")
        print(f"   📧 Check: {os.getenv('TO_EMAIL')}")
        print(f"\n🎨 New Design Features:")
        print(f"   ✅ Action items organized by priority sections")
        print(f"   ✅ Clean priority headers (🔥 High, ⚡ Medium, 📋 Low)")
        print(f"   ✅ Simplified meeting cards (title + time only)")
        print(f"   ✅ Less visual noise, better readability")
        print(f"   ✅ Consistent spacing and typography")
        
    except Exception as e:
        print(f"❌ Email test failed: {e}")


if __name__ == "__main__":
    asyncio.run(test_improved_email())