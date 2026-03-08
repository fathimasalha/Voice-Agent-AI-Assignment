import asyncio
import json
from orchestrator import AgentOrchestrator
import os

class CampaignManager:
    def __init__(self, orchestrator: AgentOrchestrator):
        self.orchestrator = orchestrator

    async def run_reminder_campaign(self, campaign_data_path="data/campaigns.json"):
        if not os.path.exists(campaign_data_path):
            print("No campaign data found.")
            return

        with open(campaign_data_path, "r") as f:
            campaigns = json.load(f)

        for event in campaigns:
            print(f"Initiating outbound call to {event['patient_name']} ({event['phone']})")
            initial_message = f"Hello {event['patient_name']}, this is a reminder for your appointment with {event['doctor_name']} tomorrow."
            
            # Simulate interaction
            response = self.orchestrator.get_response(initial_message, f"outbound_{event['id']}")
            print(f"Agent Outreach: {initial_message}")
            print(f"Patient Expected Response: {response}")

if __name__ == "__main__":
    # This would be triggered by a cron job or background worker
    pass
