import httpx
from datetime import date, datetime
from typing import List, Dict, Any, Optional
from ..models import RawMeeting, Source
from .base import MeetingSource
from .granola_token import GranolaTokenReader


class GranolaSource(MeetingSource):
    BASE_URL = "https://api.granola.ai"
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key or "")
        self.explicit_token = api_key
        self.token_reader = GranolaTokenReader() if not api_key else None
        self.base_headers = {
            "Content-Type": "application/json",
            "User-Agent": "Granola/6.491.0",
            "X-Client-Version": "6.491.0"
        }
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers with fresh access token."""
        if self.explicit_token:
            access_token = self.explicit_token
        else:
            if not self.token_reader:
                raise ValueError("No token reader available")
            try:
                tokens = self.token_reader.read_tokens()
                access_token = tokens.access_token
            except Exception as e:
                if "401" in str(e) or "unauthorized" in str(e).lower():
                    raise ValueError("Granola token expired. Open Granola app to refresh tokens.") from e
                raise
        
        headers = self.base_headers.copy()
        headers["Authorization"] = f"Bearer {access_token}"
        return headers
    
    async def fetch_meetings(self, target_date: date) -> List[RawMeeting]:
        async with httpx.AsyncClient() as client:
            try:
                documents = await self._get_documents(client)
                meetings = []
                
                for doc in documents:
                    created_at = datetime.fromisoformat(doc["created_at"].replace("Z", "+00:00"))
                    if created_at.date() == target_date:
                        meeting = await self._process_document(client, doc)
                        if meeting:
                            meetings.append(meeting)
                
                return meetings
            except Exception as e:
                print(f"Error fetching Granola meetings: {e}")
                return []
    
    async def _get_documents(self, client: httpx.AsyncClient) -> List[Dict]:
        headers = self._get_headers()
        response = await client.post(
            f"{self.BASE_URL}/v2/get-documents",
            headers=headers,
            json={"limit": 100, "offset": 0, "include_last_viewed_panel": True}
        )
        response.raise_for_status()
        return response.json().get("docs", [])
    
    async def _process_document(self, client: httpx.AsyncClient, doc: Dict) -> Optional[RawMeeting]:
        try:
            doc_id = doc["id"]
            title = doc.get("title", "Untitled Meeting")
            created_at = datetime.fromisoformat(doc["created_at"].replace("Z", "+00:00"))
            updated_at = datetime.fromisoformat(doc["updated_at"].replace("Z", "+00:00"))
            
            transcript = await self._get_transcript(client, doc_id)
            
            summary = self._extract_summary(doc.get("last_viewed_panel", {}))
            
            duration_minutes = int((updated_at - created_at).total_seconds() / 60)
            
            participants = self._extract_participants(transcript)
            
            return RawMeeting(
                source=Source.GRANOLA,
                external_id=doc_id,
                title=title,
                start_time=created_at,
                end_time=updated_at,
                duration_minutes=duration_minutes,
                participants=participants,
                transcript=transcript,
                summary=summary,
                raw_data=doc
            )
        except Exception as e:
            print(f"Error processing Granola document {doc.get('id')}: {e}")
            return None
    
    async def _get_transcript(self, client: httpx.AsyncClient, document_id: str) -> str:
        try:
            headers = self._get_headers()
            response = await client.post(
                f"{self.BASE_URL}/v1/get-document-transcript",
                headers=headers,
                json={"document_id": document_id}
            )
            response.raise_for_status()
            data = response.json()
            
            utterances = data.get("utterances", [])
            transcript_lines = []
            for utterance in utterances:
                speaker = utterance.get("speaker", "Unknown")
                text = utterance.get("text", "")
                if text:
                    transcript_lines.append(f"{speaker}: {text}")
            
            return "\n".join(transcript_lines)
        except Exception as e:
            print(f"Error fetching transcript for document {document_id}: {e}")
            return ""
    
    def _extract_summary(self, panel_data: Dict) -> str:
        if not panel_data or "content" not in panel_data:
            return ""
        
        def extract_text_from_prosemirror(node: Dict) -> str:
            texts = []
            if node.get("type") == "text":
                texts.append(node.get("text", ""))
            
            if "content" in node:
                for child in node["content"]:
                    texts.append(extract_text_from_prosemirror(child))
            
            return " ".join(texts)
        
        return extract_text_from_prosemirror(panel_data["content"]).strip()
    
    def _extract_participants(self, transcript: str) -> List[str]:
        participants = set()
        for line in transcript.split("\n"):
            if ":" in line:
                speaker = line.split(":", 1)[0].strip()
                if speaker and speaker != "Unknown":
                    participants.add(speaker)
        return list(participants)