from abc import ABC, abstractmethod
from datetime import date
from typing import List
from ..models import RawMeeting


class MeetingSource(ABC):
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    @abstractmethod
    async def fetch_meetings(self, target_date: date) -> List[RawMeeting]:
        pass