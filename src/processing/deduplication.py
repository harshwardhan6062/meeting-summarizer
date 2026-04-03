import difflib
from datetime import timedelta
from typing import List, Dict, Set
from ..models import RawMeeting, CanonicalMeeting, Source


class MeetingDeduplicator:
    def __init__(self, time_weight: float = 0.5, title_weight: float = 0.3, participant_weight: float = 0.2):
        self.time_weight = time_weight
        self.title_weight = title_weight
        self.participant_weight = participant_weight
        self.similarity_threshold = 0.5
    
    def deduplicate_meetings(self, raw_meetings: List[RawMeeting]) -> List[CanonicalMeeting]:
        if not raw_meetings:
            return []
        
        canonical_meetings: List[CanonicalMeeting] = []
        processed_ids: Set[str] = set()
        
        for i, meeting in enumerate(raw_meetings):
            if meeting.external_id in processed_ids:
                continue
            
            canonical = self._create_canonical_meeting(meeting)
            processed_ids.add(meeting.external_id)
            
            for j in range(i + 1, len(raw_meetings)):
                other_meeting = raw_meetings[j]
                if other_meeting.external_id in processed_ids:
                    continue
                
                if self._are_similar(meeting, other_meeting):
                    self._merge_meetings(canonical, other_meeting)
                    processed_ids.add(other_meeting.external_id)
            
            canonical_meetings.append(canonical)
        
        return canonical_meetings
    
    def _create_canonical_meeting(self, raw_meeting: RawMeeting) -> CanonicalMeeting:
        return CanonicalMeeting(
            title=raw_meeting.title,
            start_time=raw_meeting.start_time,
            duration_minutes=raw_meeting.duration_minutes,
            participants=raw_meeting.participants.copy(),
            sources=[raw_meeting.source],
            transcript=raw_meeting.transcript,
            summaries={raw_meeting.source: raw_meeting.summary or ""}
        )
    
    def _are_similar(self, meeting1: RawMeeting, meeting2: RawMeeting) -> bool:
        time_score = self._calculate_time_similarity(meeting1, meeting2)
        title_score = self._calculate_title_similarity(meeting1, meeting2)
        participant_score = self._calculate_participant_similarity(meeting1, meeting2)
        
        combined_score = (
            time_score * self.time_weight +
            title_score * self.title_weight +
            participant_score * self.participant_weight
        )
        
        return combined_score >= self.similarity_threshold
    
    def _calculate_time_similarity(self, meeting1: RawMeeting, meeting2: RawMeeting) -> float:
        time_diff = abs((meeting1.start_time - meeting2.start_time).total_seconds())
        max_diff_seconds = 15 * 60
        
        if time_diff <= max_diff_seconds:
            return 1.0 - (time_diff / max_diff_seconds)
        return 0.0
    
    def _calculate_title_similarity(self, meeting1: RawMeeting, meeting2: RawMeeting) -> float:
        if not meeting1.title or not meeting2.title:
            return 0.0
        
        return difflib.SequenceMatcher(None, meeting1.title.lower(), meeting2.title.lower()).ratio()
    
    def _calculate_participant_similarity(self, meeting1: RawMeeting, meeting2: RawMeeting) -> float:
        set1 = set(p.lower() for p in meeting1.participants)
        set2 = set(p.lower() for p in meeting2.participants)
        
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def _merge_meetings(self, canonical: CanonicalMeeting, raw_meeting: RawMeeting):
        canonical.sources.append(raw_meeting.source)
        
        if raw_meeting.source == Source.GRANOLA and canonical.title:
            canonical.title = raw_meeting.title
        
        if raw_meeting.transcript and (not canonical.transcript or len(raw_meeting.transcript) > len(canonical.transcript)):
            canonical.transcript = raw_meeting.transcript
        
        if raw_meeting.summary:
            canonical.summaries[raw_meeting.source] = raw_meeting.summary
        
        all_participants = set(p.lower() for p in canonical.participants)
        for participant in raw_meeting.participants:
            if participant.lower() not in all_participants:
                canonical.participants.append(participant)
                all_participants.add(participant.lower())