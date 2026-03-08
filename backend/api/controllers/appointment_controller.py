"""
Appointment Controller — Business logic for appointment operations.
Delegates to the Node.js appointment service via HTTP.
"""
import logging
import requests
from typing import Optional, Dict, Any
import os

logger = logging.getLogger("voice-agent.appointment-controller")

APPOINTMENT_SERVICE_URL = os.getenv("APPOINTMENT_SERVICE_URL", "http://localhost:3000")


class AppointmentController:
    """
    Business logic controller for appointment operations.
    Wraps the Node.js appointment service endpoints.
    """

    def __init__(self, base_url: str = None):
        self.base_url = base_url or APPOINTMENT_SERVICE_URL

    def get_doctors(self) -> list:
        """Retrieve all available doctors."""
        try:
            resp = requests.get(f"{self.base_url}/api/doctors", timeout=3.0)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Failed to fetch doctors: {e}")
            return []

    def check_availability(self, doctor_id: str, date: str) -> Dict[str, Any]:
        """Check available slots for a doctor on a date."""
        try:
            resp = requests.get(
                f"{self.base_url}/api/doctors/{doctor_id}/availability",
                params={"date": date},
                timeout=3.0,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Availability check failed: {e}")
            return {"error": str(e), "availableSlots": []}

    def book_appointment(
        self, patient_id: str, doctor_id: str, date: str, time: str
    ) -> Dict[str, Any]:
        """Book a new appointment."""
        try:
            resp = requests.post(
                f"{self.base_url}/api/appointments",
                json={
                    "patient_id": patient_id,
                    "doctor_id": doctor_id,
                    "date": date,
                    "time": time,
                },
                timeout=3.0,
            )
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Booking failed: {e}")
            return {"error": str(e)}

    def cancel_appointment(self, appointment_id: str) -> Dict[str, Any]:
        """Cancel an existing appointment."""
        try:
            resp = requests.post(
                f"{self.base_url}/api/appointments/{appointment_id}/cancel",
                timeout=3.0,
            )
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Cancellation failed: {e}")
            return {"error": str(e)}

    def reschedule_appointment(
        self, appointment_id: str, new_date: str, new_time: str
    ) -> Dict[str, Any]:
        """Reschedule an existing appointment."""
        try:
            resp = requests.post(
                f"{self.base_url}/api/appointments/{appointment_id}/reschedule",
                json={"newDate": new_date, "newTime": new_time},
                timeout=3.0,
            )
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Reschedule failed: {e}")
            return {"error": str(e)}

    def list_appointments(self) -> list:
        """List all appointments."""
        try:
            resp = requests.get(f"{self.base_url}/api/appointments", timeout=3.0)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.error(f"Failed to list appointments: {e}")
            return []
