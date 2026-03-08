import asyncio
import os
import sys

# Add the agent and root directories to path to import orchestrator and campaign_manager
sys.path.append(os.path.abspath("agent"))
sys.path.append(os.path.abspath("scheduler"))

from orchestrator import AgentOrchestrator
from campaign_manager import CampaignManager
from dotenv import load_dotenv

load_dotenv()

async def main():
    api_key = os.getenv("OPENAI_API_KEY", "your-api-key")
    base_url = os.getenv("APPOINTMENT_SERVICE_URL", "http://localhost:3000")
    
    orchestrator = AgentOrchestrator(api_key, base_url)
    manager = CampaignManager(orchestrator)
    
    print("--- Starting Outbound Campaign ---")
    await manager.run_reminder_campaign("data/campaigns.json")
    print("--- Campaign Completed ---")

if __name__ == "__main__":
    asyncio.run(main())
