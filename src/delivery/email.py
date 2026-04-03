import os
import resend
from datetime import date
from typing import List
from ..models import CanonicalMeeting, ActionItem


class EmailDelivery:
    def __init__(self):
        self.resend_api_key = os.getenv("RESEND_API_KEY", "")
        self.from_email = os.getenv("FROM_EMAIL", "")
        self.to_email = os.getenv("TO_EMAIL", "")
        
        # Initialize Resend with API key
        if self.resend_api_key:
            resend.api_key = self.resend_api_key
    
    async def send_digest(self, meetings: List[CanonicalMeeting], target_date: date):
        if not all([self.resend_api_key, self.from_email, self.to_email]):
            missing = []
            if not self.resend_api_key:
                missing.append("RESEND_API_KEY")
            if not self.from_email:
                missing.append("FROM_EMAIL")
            if not self.to_email:
                missing.append("TO_EMAIL")
            
            print(f"Missing email configuration: {', '.join(missing)}. Skipping email delivery.")
            return
        
        all_action_items = []
        for meeting in meetings:
            all_action_items.extend(meeting.action_items)
        
        all_action_items.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x.priority, 1))
        
        html_content = self._generate_html_email(meetings, all_action_items, target_date)
        text_content = self._generate_text_email(meetings, all_action_items, target_date)
        
        # Add context if this is not today's date
        today = date.today()
        if target_date == today:
            subject = f"Meeting Digest - {target_date.strftime('%B %d, %Y')}"
        elif target_date < today:
            days_ago = (today - target_date).days
            if days_ago == 1:
                subject = f"Meeting Digest - Yesterday ({target_date.strftime('%B %d, %Y')})"
            else:
                subject = f"Meeting Digest - {days_ago} days ago ({target_date.strftime('%B %d, %Y')})"
        else:
            days_ahead = (target_date - today).days
            if days_ahead == 1:
                subject = f"Meeting Digest - Tomorrow ({target_date.strftime('%B %d, %Y')})"
            else:
                subject = f"Meeting Digest - {target_date.strftime('%B %d, %Y')} (in {days_ahead} days)"
        
        try:
            # Send email using Resend
            response = resend.Emails.send({
                "from": self.from_email,
                "to": [self.to_email],
                "subject": subject,
                "html": html_content,
                "text": text_content
            })
            
            print(f"✅ Email digest sent successfully to {self.to_email}")
            print(f"📧 Resend message ID: {response.get('id', 'unknown')}")
            
        except Exception as e:
            print(f"❌ Error sending email via Resend: {e}")
    
    def _generate_html_email(self, meetings: List[CanonicalMeeting], action_items: List[ActionItem], target_date: date) -> str:
        meeting_count = len(meetings)
        action_count = len(action_items)
        
        # Add date context info
        today = date.today()
        date_context = ""
        if target_date != today:
            if target_date < today:
                days_ago = (today - target_date).days
                date_context = f" ({days_ago} day{'s' if days_ago != 1 else ''} ago)"
            else:
                days_ahead = (target_date - today).days
                date_context = f" (in {days_ahead} day{'s' if days_ahead != 1 else ''})"
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Meeting Digest</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #f4f4f4; padding: 20px; border-radius: 5px; margin-bottom: 30px; }}
                .header h1 {{ margin: 0; color: #2c3e50; }}
                .header p {{ margin: 10px 0 0 0; color: #666; }}
                .section {{ margin-bottom: 35px; }}
                .section h2 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 8px; margin-bottom: 20px; }}
                
                /* Priority Sections */
                .priority-section {{ margin-bottom: 25px; }}
                .priority-header {{ font-size: 16px; font-weight: bold; margin-bottom: 12px; padding: 8px 12px; border-radius: 4px; }}
                .priority-high-header {{ background-color: #fee; color: #c53030; border-left: 4px solid #dc3545; }}
                .priority-medium-header {{ background-color: #fffbf0; color: #d69e2e; border-left: 4px solid #ffc107; }}
                .priority-low-header {{ background-color: #f0fff4; color: #38a169; border-left: 4px solid #28a745; }}
                
                /* Clean Action Items */
                .action-item-clean {{ margin-bottom: 12px; padding: 12px 16px; background-color: white; border-radius: 4px; border-left: 3px solid #e2e8f0; }}
                .action-description {{ font-weight: 500; color: #2d3748; margin-bottom: 4px; }}
                .action-meta {{ font-size: 13px; color: #718096; }}
                
                /* Clean Meeting Cards */
                .meeting-card {{ background-color: #f8f9fa; padding: 16px; margin-bottom: 16px; border-radius: 6px; border-left: 3px solid #3498db; }}
                .meeting-title {{ font-weight: 600; color: #2c3e50; margin-bottom: 6px; font-size: 16px; }}
                .meeting-time {{ color: #666; font-size: 14px; margin-bottom: 12px; }}
                .discussion-points {{ margin-top: 8px; }}
                .discussion-points ul {{ margin: 0; padding-left: 18px; }}
                .discussion-points li {{ margin-bottom: 4px; color: #4a5568; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Meeting Digest</h1>
                <p>{target_date.strftime('%A, %B %d, %Y')}{date_context} • {meeting_count} meeting{'s' if meeting_count != 1 else ''} • {action_count} action item{'s' if action_count != 1 else ''}</p>
            </div>
        """
        
        if action_items:
            html += """
            <div class="section">
                <h2>🎯 Your Action Items</h2>
            """
            
            # Group action items by priority
            high_items = [item for item in action_items if item.priority == "high"]
            medium_items = [item for item in action_items if item.priority == "medium"]
            low_items = [item for item in action_items if item.priority == "low"]
            
            # High Priority Section
            if high_items:
                html += """
                <div class="priority-section">
                    <h3 class="priority-header priority-high-header">🔥 High Priority</h3>
                """
                for item in high_items:
                    html += f"""
                        <div class="action-item-clean">
                            <div class="action-description">{item.description}</div>
                            <div class="action-meta">📅 {item.deadline} • 📋 {item.source_meeting}</div>
                        </div>
                    """
                html += "</div>"
            
            # Medium Priority Section
            if medium_items:
                html += """
                <div class="priority-section">
                    <h3 class="priority-header priority-medium-header">⚡ Medium Priority</h3>
                """
                for item in medium_items:
                    html += f"""
                        <div class="action-item-clean">
                            <div class="action-description">{item.description}</div>
                            <div class="action-meta">📅 {item.deadline} • 📋 {item.source_meeting}</div>
                        </div>
                    """
                html += "</div>"
            
            # Low Priority Section
            if low_items:
                html += """
                <div class="priority-section">
                    <h3 class="priority-header priority-low-header">📋 Low Priority</h3>
                """
                for item in low_items:
                    html += f"""
                        <div class="action-item-clean">
                            <div class="action-description">{item.description}</div>
                            <div class="action-meta">📅 {item.deadline} • 📋 {item.source_meeting}</div>
                        </div>
                    """
                html += "</div>"
            
            html += "</div>"
        
        if meetings:
            html += """
            <div class="section">
                <h2>📅 Meetings</h2>
            """
            
            for meeting in meetings:
                start_time = meeting.start_time.strftime("%I:%M %p") if meeting.start_time else "Unknown time"
                
                html += f"""
                    <div class="meeting-card">
                        <div class="meeting-title">{meeting.title}</div>
                        <div class="meeting-time">🕒 {start_time}</div>
                """
                
                if meeting.discussion_points:
                    html += """
                        <div class="discussion-points">
                            <strong>Key Discussion Points:</strong>
                            <ul>
                    """
                    for point in meeting.discussion_points:
                        html += f"<li>{point}</li>"
                    html += """
                            </ul>
                        </div>
                    """
                
                html += """
                    </div>
                """
            
            html += """
            </div>
            """
        
        html += """
        </body>
        </html>
        """
        
        return html
    
    def _generate_text_email(self, meetings: List[CanonicalMeeting], action_items: List[ActionItem], target_date: date) -> str:
        lines = []
        
        # Add date context for text email too
        today = date.today()
        date_context = ""
        if target_date != today:
            if target_date < today:
                days_ago = (today - target_date).days
                date_context = f" ({days_ago} day{'s' if days_ago != 1 else ''} ago)"
            else:
                days_ahead = (target_date - today).days
                date_context = f" (in {days_ahead} day{'s' if days_ahead != 1 else ''})"
        
        lines.append("MEETING DIGEST")
        lines.append("=" * 50)
        lines.append(f"{target_date.strftime('%A, %B %d, %Y')}{date_context}")
        lines.append(f"{len(meetings)} meeting{'s' if len(meetings) != 1 else ''} • {len(action_items)} action item{'s' if len(action_items) != 1 else ''}")
        lines.append("")
        
        if action_items:
            lines.append("YOUR ACTION ITEMS")
            lines.append("-" * 30)
            
            # Group by priority
            high_items = [item for item in action_items if item.priority == "high"]
            medium_items = [item for item in action_items if item.priority == "medium"] 
            low_items = [item for item in action_items if item.priority == "low"]
            
            if high_items:
                lines.append("🔥 HIGH PRIORITY")
                for item in high_items:
                    lines.append(f"• {item.description}")
                    lines.append(f"  📅 {item.deadline} • 📋 {item.source_meeting}")
                lines.append("")
            
            if medium_items:
                lines.append("⚡ MEDIUM PRIORITY")
                for item in medium_items:
                    lines.append(f"• {item.description}")
                    lines.append(f"  📅 {item.deadline} • 📋 {item.source_meeting}")
                lines.append("")
            
            if low_items:
                lines.append("📋 LOW PRIORITY")
                for item in low_items:
                    lines.append(f"• {item.description}")
                    lines.append(f"  📅 {item.deadline} • 📋 {item.source_meeting}")
                lines.append("")
        
        if meetings:
            lines.append("MEETINGS")
            lines.append("-" * 30)
            
            for meeting in meetings:
                lines.append(f"📅 {meeting.title}")
                start_time = meeting.start_time.strftime("%I:%M %p") if meeting.start_time else "Unknown time"
                lines.append(f"🕒 {start_time}")
                
                if meeting.discussion_points:
                    lines.append("Key Discussion Points:")
                    for point in meeting.discussion_points:
                        lines.append(f"  • {point}")
                
                lines.append("")
        
        return "\n".join(lines)