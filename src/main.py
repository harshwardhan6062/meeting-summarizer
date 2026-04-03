import asyncio
import os
from datetime import date, datetime
from typing import List, Optional
from pathlib import Path
from dotenv import load_dotenv

from .models import RawMeeting, CanonicalMeeting
from .sources.granola import GranolaSource
from .sources.fireflies import FirefliesSource
from .processing.deduplication import MeetingDeduplicator
from .processing.extraction import LLMExtractor
from .delivery.email import EmailDelivery


def parse_target_date() -> date:
    """Parse target date from environment variable or use today."""
    target_date_str = os.getenv("TARGET_DATE", "").strip()
    
    if not target_date_str:
        return date.today()
    
    try:
        parsed_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        
        # Add reasonable date range validation
        today = date.today()
        days_difference = abs((parsed_date - today).days)
        
        if days_difference > 365:
            print(f"⚠️  Date '{target_date_str}' is more than a year from today. Using today instead.")
            return today
        
        # Warn for future dates (but allow them)
        if parsed_date > today:
            days_ahead = (parsed_date - today).days
            print(f"ℹ️  Processing future date: {days_ahead} day{'s' if days_ahead != 1 else ''} from now")
        
        return parsed_date
    except ValueError:
        print(f"⚠️  Invalid date format '{target_date_str}'. Expected YYYY-MM-DD. Using today instead.")
        return date.today()


def load_environment():
    """Load environment variables from .env file if it exists."""
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✅ Loaded environment variables from {env_path}")
    else:
        print("ℹ️  No .env file found, using system environment variables")


async def main():
    load_environment()
    print("🚀 Starting Meeting Digest...")
    
    target_date = parse_target_date()
    is_custom_date = os.getenv("TARGET_DATE", "").strip() != ""
    
    if is_custom_date:
        print(f"📅 Processing meetings for custom date: {target_date.strftime('%Y-%m-%d')}")
    else:
        print(f"📅 Processing meetings for today: {target_date.strftime('%Y-%m-%d')}")
    
    sources = []
    
    granola_token = os.getenv("GRANOLA_TOKEN")
    if granola_token:
        sources.append(GranolaSource(granola_token))
        print("✅ Granola source initialized with environment token")
    else:
        try:
            granola_source = GranolaSource()
            sources.append(granola_source)
            token_path = granola_source.token_reader.get_token_file_path()
            print(f"✅ Granola source initialized with local token from {token_path}")
        except Exception as e:
            print(f"⚠️  {e}")
    
    fireflies_key = os.getenv("FIREFLIES_API_KEY")
    if fireflies_key:
        sources.append(FirefliesSource(fireflies_key))
        print("✅ Fireflies source initialized")
    else:
        print("⚠️  Fireflies API key not found, skipping Fireflies source")
    
    if not sources:
        print("❌ No sources available. Please install Granola app and log in, set GRANOLA_TOKEN environment variable, and/or configure FIREFLIES_API_KEY.")
        return
    
    print(f"🔍 Fetching meetings from {len(sources)} source(s)...")
    
    all_raw_meetings: List[RawMeeting] = []
    
    for source in sources:
        try:
            meetings = await source.fetch_meetings(target_date)
            all_raw_meetings.extend(meetings)
            source_name = source.__class__.__name__.replace("Source", "")
            print(f"📥 Found {len(meetings)} meetings from {source_name}")
        except Exception as e:
            source_name = source.__class__.__name__.replace("Source", "")
            print(f"❌ Error fetching from {source_name}: {e}")
    
    if not all_raw_meetings:
        print("📭 No meetings found for today")
        return
    
    print(f"🔄 Deduplicating {len(all_raw_meetings)} raw meetings...")
    deduplicator = MeetingDeduplicator()
    canonical_meetings = deduplicator.deduplicate_meetings(all_raw_meetings)
    print(f"✅ Deduplicated to {len(canonical_meetings)} canonical meetings")
    
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        print("⚠️  Anthropic API key not found, skipping LLM extraction")
        canonical_meetings_with_insights = canonical_meetings
    else:
        print("🧠 Extracting insights with Claude...")
        extractor = LLMExtractor(anthropic_key)
        canonical_meetings_with_insights = []
        
        for i, meeting in enumerate(canonical_meetings, 1):
            print(f"  Processing meeting {i}/{len(canonical_meetings)}: {meeting.title}")
            try:
                enhanced_meeting = await extractor.extract_insights(meeting)
                canonical_meetings_with_insights.append(enhanced_meeting)
                
                action_count = len(enhanced_meeting.action_items)
                discussion_count = len(enhanced_meeting.discussion_points)
                print(f"    ✅ Extracted {discussion_count} discussion points, {action_count} action items")
            except Exception as e:
                print(f"    ❌ Error extracting insights: {e}")
                canonical_meetings_with_insights.append(meeting)
    
    total_action_items = sum(len(m.action_items) for m in canonical_meetings_with_insights)
    print(f"📧 Sending email digest with {len(canonical_meetings_with_insights)} meetings and {total_action_items} action items...")
    
    # Check if this is a dry run (skip email sending)
    dry_run = os.getenv("DRY_RUN", "").lower() in ("true", "1", "yes")
    
    if dry_run:
        print("🧪 DRY RUN MODE: Skipping email delivery")
        print(f"📧 Would send digest with {len(canonical_meetings_with_insights)} meetings and {total_action_items} action items")
        
        # Show a preview of what would be sent
        if canonical_meetings_with_insights:
            print("\n📋 Preview of meetings found:")
            for meeting in canonical_meetings_with_insights:
                action_count = len(meeting.action_items)
                discussion_count = len(meeting.discussion_points)
                sources = ", ".join([s.value.title() for s in meeting.sources])
                print(f"  • {meeting.title} ({sources}) - {discussion_count} points, {action_count} actions")
    else:
        email_delivery = EmailDelivery()
        try:
            await email_delivery.send_digest(canonical_meetings_with_insights, target_date)
        except Exception as e:
            print(f"❌ Error sending email: {e}")
    
    print("✨ Meeting digest complete!")


if __name__ == "__main__":
    asyncio.run(main())