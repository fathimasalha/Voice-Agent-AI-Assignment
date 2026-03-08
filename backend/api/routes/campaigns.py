"""
Campaign Routes — REST API for outbound campaign management.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from scheduler.campaign_jobs.campaign_manager import CampaignManager

router = APIRouter(tags=["campaigns"])
campaign_manager = CampaignManager()


class TriggerCampaignRequest(BaseModel):
    campaign_type: str = "reminder"  # reminder, follow_up, vaccination


@router.get("/campaigns")
async def list_campaigns():
    """List all campaign events."""
    return campaign_manager.get_campaigns()


@router.post("/campaigns/trigger")
async def trigger_campaign(body: TriggerCampaignRequest):
    """Trigger an outbound campaign batch."""
    results = await campaign_manager.run_campaign(body.campaign_type)
    return {"status": "completed", "results": results}


@router.get("/campaigns/status")
async def campaign_status():
    """Get campaign execution status."""
    return campaign_manager.get_status()
