"""
Appointment Routes — REST API for appointment management.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from api.controllers.appointment_controller import AppointmentController

router = APIRouter(tags=["appointments"])
controller = AppointmentController()


class BookRequest(BaseModel):
    patient_id: str
    doctor_id: str
    date: str
    time: str


class RescheduleRequest(BaseModel):
    new_date: str
    new_time: str


@router.get("/appointments")
async def list_appointments():
    """List all appointments."""
    return controller.list_appointments()


@router.post("/appointments")
async def create_appointment(body: BookRequest):
    """Book a new appointment."""
    result = controller.book_appointment(
        body.patient_id, body.doctor_id, body.date, body.time
    )
    if "error" in result:
        raise HTTPException(status_code=409, detail=result["error"])
    return result


@router.post("/appointments/{appointment_id}/cancel")
async def cancel_appointment(appointment_id: str):
    """Cancel an appointment."""
    result = controller.cancel_appointment(appointment_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/appointments/{appointment_id}/reschedule")
async def reschedule_appointment(appointment_id: str, body: RescheduleRequest):
    """Reschedule an appointment."""
    result = controller.reschedule_appointment(
        appointment_id, body.new_date, body.new_time
    )
    if "error" in result:
        raise HTTPException(status_code=409, detail=result["error"])
    return result
