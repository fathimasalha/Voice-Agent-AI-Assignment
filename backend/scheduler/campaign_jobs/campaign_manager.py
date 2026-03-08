"""
Campaign Manager — Outbound campaign scheduler.
Manages appointment reminders, follow-up consultations,
and vaccination reminders via AI-initiated conversations.
"""
import json
import os
import logging
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger("voice-agent.campaign-manager")

CAMPAIGNS_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "campaigns.json"
)


class CampaignManager:
    """
    Outbound Campaign Manager for:
    - Appointment reminders
    - Follow-up consultations
    - Vaccination reminders

    In production, this would:
    1. Poll a job queue (Redis/RabbitMQ) for scheduled campaigns
    2. Initiate calls via telephony integration (Twilio/Vonage)
    3. Use the AI agent to handle the conversation
    4. Track outcomes and update appointment records
    """

    def __init__(self):
        self.campaigns: List[Dict[str, Any]] = []
        self.execution_log: List[Dict[str, Any]] = []
        self._load_campaigns()

    def _load_campaigns(self):
        """Load campaign data from file."""
        if os.path.exists(CAMPAIGNS_FILE):
            try:
                with open(CAMPAIGNS_FILE, "r", encoding="utf-8") as f:
                    self.campaigns = json.load(f)
                logger.info(f"Loaded {len(self.campaigns)} campaign events")
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Failed to load campaigns: {e}")
                self.campaigns = []
        else:
            # Seed default campaign data
            self.campaigns = [
                {
                    "id": "c1",
                    "patient_name": "Ananya Sharma",
                    "phone": "+91 9876543210",
                    "doctor_name": "Dr. Sharma",
                    "language": "HI",
                    "campaign_type": "reminder",
                },
                {
                    "id": "c2",
                    "patient_name": "Karthik Raja",
                    "phone": "+91 9123456789",
                    "doctor_name": "Dr. Krishnan",
                    "language": "TA",
                    "campaign_type": "reminder",
                },
                {
                    "id": "c3",
                    "patient_name": "John Doe",
                    "phone": "+91 9988776655",
                    "doctor_name": "Dr. Patel",
                    "language": "EN",
                    "campaign_type": "follow_up",
                },
            ]
            self._save_campaigns()

    def _save_campaigns(self):
        """Save campaign data to file."""
        os.makedirs(os.path.dirname(CAMPAIGNS_FILE), exist_ok=True)
        with open(CAMPAIGNS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.campaigns, f, indent=2, ensure_ascii=False)

    def get_campaigns(self) -> List[Dict[str, Any]]:
        """Get all campaign events."""
        return self.campaigns

    def get_status(self) -> Dict[str, Any]:
        """Get campaign execution status."""
        return {
            "total_campaigns": len(self.campaigns),
            "executed": len(self.execution_log),
            "last_run": self.execution_log[-1]["timestamp"] if self.execution_log else None,
            "log": self.execution_log[-10:],  # Last 10 entries
        }

    async def run_campaign(self, campaign_type: str = "reminder") -> List[Dict[str, Any]]:
        """
        Execute an outbound campaign batch.

        For each campaign event:
        1. Generate the outreach message in the patient's language
        2. Log the simulated call initiation
        3. Record the outcome

        In production, this would initiate actual phone calls
        via Twilio/Vonage with the AI agent handling the conversation.
        """
        results = []
        filtered = [c for c in self.campaigns if c.get("campaign_type", "reminder") == campaign_type]

        if not filtered:
            filtered = self.campaigns  # Fall back to all campaigns

        for event in filtered:
            message = self._generate_outreach_message(event)

            result = {
                "campaign_id": event["id"],
                "patient_name": event["patient_name"],
                "phone": event["phone"],
                "language": event["language"],
                "message": message,
                "status": "delivered",
                "timestamp": datetime.now().isoformat(),
            }

            results.append(result)
            self.execution_log.append(result)

            logger.info(
                f"Campaign [{event['id']}] → {event['patient_name']} "
                f"({event['phone']}): {message[:50]}..."
            )

        return results

    def _generate_outreach_message(self, event: Dict[str, Any]) -> str:
        """Generate a language-appropriate outreach message."""
        lang = event.get("language", "EN")
        name = event["patient_name"]
        doctor = event["doctor_name"]
        campaign_type = event.get("campaign_type", "reminder")

        if campaign_type == "reminder":
            if lang == "HI":
                return f"नमस्ते {name}, यह {doctor} के साथ आपकी कल की अपॉइंटमेंट की याद दिलाने के लिए है। क्या आप आना चाहेंगे या पुनर्निर्धारित करना चाहेंगे?"
            if lang == "TA":
                return f"வணக்கம் {name}, இது நாளை {doctor} உடனான உங்கள் சந்திப்பை நினைவூட்டுவதற்கானது. நீங்கள் வருவீர்களா அல்லது மாற்ற விரும்புகிறீர்களா?"
            return f"Hello {name}, this is a reminder for your appointment with {doctor} tomorrow. Would you like to confirm or reschedule?"

        elif campaign_type == "follow_up":
            if lang == "HI":
                return f"नमस्ते {name}, यह {doctor} की ओर से एक फॉलो-अप कॉल है। आप कैसा महसूस कर रहे हैं?"
            if lang == "TA":
                return f"வணக்கம் {name}, இது {doctor} இடமிருந்து ஒரு பின்தொடர்தல் அழைப்பு. நீங்கள் எப்படி உணர்கிறீர்கள்?"
            return f"Hello {name}, this is a follow-up call from {doctor}'s office. How are you feeling?"

        else:  # vaccination
            if lang == "HI":
                return f"नमस्ते {name}, आपकी टीकाकरण की अगली खुराक लेने का समय आ गया है। क्या आप अपॉइंटमेंट बुक करना चाहेंगे?"
            if lang == "TA":
                return f"வணக்கம் {name}, உங்கள் அடுத்த தடுப்பூசி டோஸ் எடுக்க வேண்டிய நேரம் வந்துவிட்டது. சந்திப்பு பதிவு செய்ய விரும்புகிறீர்களா?"
            return f"Hello {name}, it's time for your next vaccination dose. Would you like to book an appointment?"
