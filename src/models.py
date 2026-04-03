from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional
from uuid import UUID, uuid4


class Source(Enum):
    GRANOLA = "granola"
    FIREFLIES = "fireflies"


@dataclass
class ActionItem:
    description: str
    assignee: str
    deadline: Optional[str] = None
    source_meeting: Optional[str] = None
    priority: str = "medium"


@dataclass
class RawMeeting:
    source: Source
    external_id: str
    title: str
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    participants: List[str]
    transcript: Optional[str] = None
    summary: Optional[str] = None
    action_items: List[str] = field(default_factory=list)
    raw_data: Dict = field(default_factory=dict)


@dataclass
class CanonicalMeeting:
    id: UUID = field(default_factory=uuid4)
    title: str = ""
    start_time: Optional[datetime] = None
    duration_minutes: int = 0
    participants: List[str] = field(default_factory=list)
    sources: List[Source] = field(default_factory=list)
    transcript: Optional[str] = None
    summaries: Dict[Source, str] = field(default_factory=dict)
    discussion_points: List[str] = field(default_factory=list)
    action_items: List[ActionItem] = field(default_factory=list)