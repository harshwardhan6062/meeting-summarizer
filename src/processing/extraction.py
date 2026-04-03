import json
import re
import os
from typing import List, Optional
from anthropic import Anthropic
from ..models import CanonicalMeeting, ActionItem


class LLMExtractor:
    def __init__(self, api_key: str):
        self.client = Anthropic(api_key=api_key)
        self.model = "claude-sonnet-4-20250514"
        self.user_name = os.getenv("USER_NAME", "")
        self.user_aliases = [alias.strip() for alias in os.getenv("USER_ALIASES", "").split(",") if alias.strip()]
    
    async def extract_insights(self, meeting: CanonicalMeeting) -> CanonicalMeeting:
        content = self._prepare_meeting_content(meeting)
        if not content:
            return meeting
        
        discussion_points = await self._extract_discussion_points(content)
        action_items = await self._extract_action_items(content, meeting.title)
        
        meeting.discussion_points = discussion_points
        meeting.action_items = action_items
        
        return meeting
    
    def _prepare_meeting_content(self, meeting: CanonicalMeeting) -> str:
        content_parts = []
        
        content_parts.append(f"Meeting Title: {meeting.title}")
        
        if meeting.participants:
            content_parts.append(f"Participants: {', '.join(meeting.participants)}")
        
        if meeting.summaries:
            for source, summary in meeting.summaries.items():
                if summary:
                    content_parts.append(f"{source.value.title()} Summary: {summary}")
        
        if meeting.transcript:
            content_parts.append(f"Transcript:\n{meeting.transcript}")
        
        return "\n\n".join(content_parts)
    
    async def _extract_discussion_points(self, content: str) -> List[str]:
        prompt = """
        Please analyze the following meeting content and extract 3-7 key discussion points. Focus on:
        - Substantive topics that were discussed
        - Important decisions made
        - Key outcomes or conclusions
        - Skip logistics, scheduling, and administrative details
        
        Return the discussion points as a plain list, one point per line, without numbers or bullet points.
        
        Meeting content:
        """ + content
        
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            points_text = response.content[0].text.strip()
            discussion_points = [point.strip() for point in points_text.split('\n') if point.strip()]
            return discussion_points[:7]
        except Exception as e:
            print(f"Error extracting discussion points: {e}")
            return []
    
    async def _extract_action_items(self, content: str, meeting_title: str) -> List[ActionItem]:
        if not self.user_name:
            return []
        
        all_names = [self.user_name] + self.user_aliases
        names_text = ", ".join(all_names)
        
        prompt = f"""
        Please analyze the following meeting content and extract action items that are specifically assigned to or involve "{self.user_name}" (also known as: {names_text}).
        
        Look for:
        - Tasks explicitly assigned to these names
        - Commitments made by these names
        - Follow-up actions these names agreed to do
        
        Return the result as a JSON array with objects containing:
        - description: Clear description of the action item
        - deadline: Extracted deadline or "Not specified"
        - priority: "high", "medium", or "low" based on urgency/importance
        
        If no relevant action items are found, return an empty array [].
        
        Meeting content:
        """ + content
        
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = response.content[0].text.strip()
            
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(1)
            else:
                json_text = response_text
            
            try:
                action_data = json.loads(json_text)
                if not isinstance(action_data, list):
                    return []
                
                action_items = []
                for item in action_data:
                    if isinstance(item, dict) and "description" in item:
                        action_item = ActionItem(
                            description=item["description"],
                            assignee=self.user_name,
                            deadline=item.get("deadline", "Not specified"),
                            source_meeting=meeting_title,
                            priority=item.get("priority", "medium")
                        )
                        action_items.append(action_item)
                
                return action_items
            except json.JSONDecodeError as e:
                print(f"Error parsing action items JSON: {e}")
                return []
        except Exception as e:
            print(f"Error extracting action items: {e}")
            return []