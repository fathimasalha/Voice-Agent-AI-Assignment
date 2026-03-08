"""
Persistent Memory — Patient preference store.
Stores patient preferences across sessions:
- preferred_language
- preferred_doctor
- previous_appointments

Uses PostgreSQL-ready JSON fallback for local development.
"""
import json
import os
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("voice-agent.patient-store")

DEFAULT_STORE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "patient_preferences.json"
)


class PatientStore:
    """
    Persistent patient preference store.

    In production, this maps to the PostgreSQL `patients` table.
    For local dev, uses a JSON file.

    Schema:
        patient_id → {
            preferred_language: str,
            preferred_doctor: str,
            previous_appointments: list[str],
            name: str,
        }
    """

    def __init__(self, storage_path: str = None, db_url: str = None):
        self.storage_path = storage_path or DEFAULT_STORE_PATH
        self._db = None
        self._store: Dict[str, Dict[str, Any]] = {}

        # Try PostgreSQL connection
        if db_url:
            try:
                # In production: use SQLAlchemy or asyncpg
                logger.info("Patient store would connect to PostgreSQL")
            except Exception as e:
                logger.warning(f"PostgreSQL unavailable: {e}")

        # Load from JSON file
        self._load()
        logger.info(f"Patient store initialized ({len(self._store)} patients)")

    def _load(self):
        """Load patient preferences from JSON file."""
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    self._store = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._store = {}
        else:
            # Seed with default patient
            self._store = {
                "p101": {
                    "name": "Default Patient",
                    "preferred_language": "English",
                    "preferred_doctor": None,
                    "previous_appointments": [],
                }
            }
            self._save()

    def _save(self):
        """Persist patient preferences to JSON file."""
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(self._store, f, indent=2, ensure_ascii=False)

    def get_patient(self, patient_id: str) -> Dict[str, Any]:
        """Get patient preferences."""
        return self._store.get(patient_id, {
            "preferred_language": "English",
            "preferred_doctor": None,
            "previous_appointments": [],
        })

    def get_language(self, patient_id: str) -> str:
        """Get patient's preferred language."""
        prefs = self.get_patient(patient_id)
        return prefs.get("preferred_language", "English")

    def update_language(self, patient_id: str, language: str):
        """Update patient's preferred language."""
        if patient_id not in self._store:
            self._store[patient_id] = {
                "preferred_language": language,
                "preferred_doctor": None,
                "previous_appointments": [],
            }
        else:
            self._store[patient_id]["preferred_language"] = language
        self._save()
        logger.debug(f"Updated language for {patient_id}: {language}")

    def update_doctor_preference(self, patient_id: str, doctor_id: str):
        """Update patient's preferred doctor."""
        if patient_id not in self._store:
            self._store[patient_id] = {
                "preferred_language": "English",
                "preferred_doctor": doctor_id,
                "previous_appointments": [],
            }
        else:
            self._store[patient_id]["preferred_doctor"] = doctor_id
        self._save()

    def add_appointment_to_history(self, patient_id: str, appointment_id: str):
        """Track appointment in patient history."""
        patient = self.get_patient(patient_id)
        if "previous_appointments" not in patient:
            patient["previous_appointments"] = []
        patient["previous_appointments"].append(appointment_id)
        self._store[patient_id] = patient
        self._save()
