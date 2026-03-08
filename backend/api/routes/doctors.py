"""
Doctor Routes — REST API for doctor information and availability.
"""
from fastapi import APIRouter, Query
from api.controllers.appointment_controller import AppointmentController

router = APIRouter(tags=["doctors"])
controller = AppointmentController()


@router.get("/doctors")
async def list_doctors():
    """List all available doctors."""
    return controller.get_doctors()


@router.get("/doctors/{doctor_id}/availability")
async def check_availability(doctor_id: str, date: str = Query(...)):
    """Check available slots for a doctor on a given date."""
    return controller.check_availability(doctor_id, date)
