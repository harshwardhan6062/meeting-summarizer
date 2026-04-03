import httpx
from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional
from ..models import RawMeeting, Source
from .base import MeetingSource


class FirefliesSource(MeetingSource):
    GRAPHQL_URL = "https://api.fireflies.ai/graphql"
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    async def fetch_meetings(self, target_date: date) -> List[RawMeeting]:
        async with httpx.AsyncClient() as client:
            try:
                from_date = datetime.combine(target_date, datetime.min.time())
                to_date = datetime.combine(target_date, datetime.max.time())
                
                query = """
                query GetTranscripts($fromDate: DateTime, $toDate: DateTime) {
                  transcripts(from_date: $fromDate, to_date: $toDate) {
                    id
                    title
                    date
                    duration
                    participants
                    sentences { text, speaker_name }
                    summary { overview, action_items }
                  }
                }
                """
                
                variables = {
                    "fromDate": from_date.isoformat(),
                    "toDate": to_date.isoformat()
                }
                
                response = await client.post(
                    self.GRAPHQL_URL,
                    headers=self.headers,
                    json={"query": query, "variables": variables}
                )
                response.raise_for_status()
                
                data = response.json()
                if "errors" in data:
                    print(f"GraphQL errors: {data['errors']}")
                    return []
                
                transcripts = data.get("data", {}).get("transcripts", [])
                meetings = []
                
                for transcript_data in transcripts:
                    meeting = self._process_transcript(transcript_data)
                    if meeting:
                        meetings.append(meeting)
                
                return meetings
            except Exception as e:
                print(f"Error fetching Fireflies meetings: {e}")
                return []
    
    def _process_transcript(self, transcript_data: Dict) -> Optional[RawMeeting]:
        try:
            transcript_id = transcript_data["id"]
            title = transcript_data.get("title", "Untitled Meeting")
            
            date_str = transcript_data["date"]
            start_time = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            
            duration_minutes = transcript_data.get("duration", 0)
            end_time = start_time + timedelta(minutes=duration_minutes)
            
            participants = transcript_data.get("participants", [])
            
            sentences = transcript_data.get("sentences", [])
            transcript_lines = []
            for sentence in sentences:
                speaker = sentence.get("speaker_name", "Unknown")
                text = sentence.get("text", "")
                if text:
                    transcript_lines.append(f"{speaker}: {text}")
            transcript = "\n".join(transcript_lines)
            
            summary_data = transcript_data.get("summary", {})
            summary = summary_data.get("overview", "") if summary_data else ""
            
            action_items = []
            if summary_data and "action_items" in summary_data:
                action_items = summary_data.get("action_items", [])
            
            return RawMeeting(
                source=Source.FIREFLIES,
                external_id=transcript_id,
                title=title,
                start_time=start_time,
                end_time=end_time,
                duration_minutes=duration_minutes,
                participants=participants,
                transcript=transcript,
                summary=summary,
                action_items=action_items,
                raw_data=transcript_data
            )
        except Exception as e:
            print(f"Error processing Fireflies transcript {transcript_data.get('id')}: {e}")
            return None