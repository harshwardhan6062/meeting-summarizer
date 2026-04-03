#!/usr/bin/env python3
"""
Test script to demonstrate how overlapping meetings from Granola and Fireflies are handled.
"""

import asyncio
from datetime import datetime
from src.models import RawMeeting, Source
from src.processing.deduplication import MeetingDeduplicator
from src.processing.extraction import LLMExtractor
from src.delivery.email import EmailDelivery
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)


def create_overlapping_meetings():
    """Create mock overlapping meetings from both sources."""
    
    # Same meeting from Granola
    granola_meeting = RawMeeting(
        source=Source.GRANOLA,
        external_id="granola_123",
        title="Team Standup - Q1 Planning",
        start_time=datetime(2025, 1, 24, 10, 0),
        end_time=datetime(2025, 1, 24, 10, 30),
        duration_minutes=30,
        participants=["Harshwardhan Koushik", "Alice Johnson", "Bob Smith"],
        transcript="Alice: Let's discuss Q1 priorities.\nHarshwardhan: I'll focus on API improvements.\nBob: Frontend redesign is my priority.",
        summary="Discussed Q1 planning and individual priorities. Team aligned on key objectives.",
    )
    
    # Same meeting from Fireflies (slightly different data)
    fireflies_meeting = RawMeeting(
        source=Source.FIREFLIES,
        external_id="fireflies_456", 
        title="Team Standup Q1 Planning Meeting",  # Slightly different title
        start_time=datetime(2025, 1, 24, 10, 2),  # 2 minutes later (within 15 min threshold)
        end_time=datetime(2025, 1, 24, 10, 32),
        duration_minutes=30,
        participants=["Harshwardhan Koushik", "Alice J", "Bob Smith", "Carol Wilson"],  # Different participant names + extra person
        transcript="Alice J: Good morning team. Let's start with Q1 planning discussion.\nHarshwardhan Koushik: My focus will be on API enhancements and performance improvements.\nBob Smith: I'm prioritizing the frontend redesign project.\nCarol Wilson: I'll support both initiatives with design resources.",
        summary="Q1 planning session with team alignment on priorities. API improvements, frontend redesign, and design support discussed.",
    )
    
    # A completely different meeting (should not be merged)
    different_meeting = RawMeeting(
        source=Source.GRANOLA,
        external_id="granola_789",
        title="Client Review Meeting",
        start_time=datetime(2025, 1, 24, 14, 0),
        end_time=datetime(2025, 1, 24, 15, 0), 
        duration_minutes=60,
        participants=["Harshwardhan Koushik", "Client Representative"],
        transcript="Client: We're happy with the progress.\nHarshwardhan: Thank you. Next milestone is API completion.",
        summary="Positive client feedback on current progress. Next milestone discussed.",
    )
    
    return [granola_meeting, fireflies_meeting, different_meeting]


async def test_deduplication_and_processing():
    """Test the complete flow with overlapping meetings."""
    
    print("🧪 Testing Overlapping Meeting Deduplication")
    print("=" * 60)
    
    # Create test data
    raw_meetings = create_overlapping_meetings()
    
    print("📋 Input: Raw meetings from both sources")
    for meeting in raw_meetings:
        print(f"   {meeting.source.value.upper()}: {meeting.title} at {meeting.start_time.strftime('%H:%M')} ({len(meeting.participants)} participants)")
    
    print(f"\n🔍 Total raw meetings: {len(raw_meetings)}")
    
    # Step 1: Deduplication
    print("\n🔄 Step 1: Deduplication")
    deduplicator = MeetingDeduplicator()
    canonical_meetings = deduplicator.deduplicate_meetings(raw_meetings)
    
    print(f"✅ Deduplicated to {len(canonical_meetings)} canonical meetings:")
    
    for i, meeting in enumerate(canonical_meetings, 1):
        sources = [s.value.upper() for s in meeting.sources]
        print(f"\n📅 Meeting {i}: {meeting.title}")
        print(f"   Sources: {', '.join(sources)}")
        print(f"   Participants: {len(meeting.participants)} ({', '.join(meeting.participants)})")
        print(f"   Start time: {meeting.start_time.strftime('%H:%M')}")
        print(f"   Duration: {meeting.duration_minutes} minutes")
        
        if len(meeting.sources) > 1:
            print(f"   📝 Multiple summaries available:")
            for source, summary in meeting.summaries.items():
                print(f"      {source.value.upper()}: {summary[:50]}...")
            
            print(f"   📋 Transcript used: {len(meeting.transcript)} chars (from longest source)")
    
    # Step 2: AI Processing (if API key available)
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if anthropic_key:
        print(f"\n🧠 Step 2: AI Processing with Claude")
        extractor = LLMExtractor(anthropic_key)
        
        for i, meeting in enumerate(canonical_meetings, 1):
            print(f"   Processing meeting {i}: {meeting.title}")
            enhanced_meeting = await extractor.extract_insights(meeting)
            
            print(f"      Discussion points: {len(enhanced_meeting.discussion_points)}")
            for point in enhanced_meeting.discussion_points[:3]:  # Show first 3
                print(f"         • {point}")
            if len(enhanced_meeting.discussion_points) > 3:
                print(f"         ... and {len(enhanced_meeting.discussion_points) - 3} more")
            
            print(f"      Action items for you: {len(enhanced_meeting.action_items)}")
            for item in enhanced_meeting.action_items:
                print(f"         [{item.priority.upper()}] {item.description}")
            
            canonical_meetings[i-1] = enhanced_meeting
    else:
        print(f"\n⚠️  No Anthropic API key - skipping AI processing")
    
    # Step 3: Email generation preview
    print(f"\n📧 Step 3: Email Content Preview")
    email_delivery = EmailDelivery()
    
    # Show what the email subject would be
    from datetime import date
    target_date = date(2025, 1, 24)
    today = date.today()
    
    if target_date == today:
        subject = f"Meeting Digest - {target_date.strftime('%B %d, %Y')}"
    elif target_date < today:
        days_ago = (today - target_date).days
        subject = f"Meeting Digest - {days_ago} days ago ({target_date.strftime('%B %d, %Y')})"
    else:
        days_ahead = (target_date - today).days
        subject = f"Meeting Digest - {target_date.strftime('%B %d, %Y')} (in {days_ahead} days)"
    
    total_action_items = sum(len(m.action_items) for m in canonical_meetings)
    
    print(f"   📧 Email Subject: {subject}")
    print(f"   📊 Email Content:")
    print(f"      • {len(canonical_meetings)} meetings")
    print(f"      • {total_action_items} action items")
    print(f"      • Merged sources shown in meeting cards")
    print(f"      • Combined participant lists")
    print(f"      • Best transcript used (longest/most complete)")
    
    return canonical_meetings


if __name__ == "__main__":
    asyncio.run(test_deduplication_and_processing())