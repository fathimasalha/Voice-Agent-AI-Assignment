"""
Database Models & Schemas
Pydantic models for API validation and PostgreSQL DDL reference.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


# ── Enums ────────────────────────────────────────────────
class AppointmentStatus(str, Enum):
    BOOKED = "booked"
    CANCELLED = "cancelled"
    ATTENDED = "attended"
    NO_SHOW = "no_show"


class Language(str, Enum):
    ENGLISH = "English"
    HINDI = "Hindi"
    TAMIL = "Tamil"


# ── Pydantic Models ──────────────────────────────────────
class Doctor(BaseModel):
    id: str
    name: str
    specialty: str
    available_slots: List[str] = Field(alias="availableSlots", default=[])

    class Config:
        populate_by_name = True


class Patient(BaseModel):
    id: str
    name: str
    phone: Optional[str] = None
    preferred_language: Language = Language.ENGLISH
    previous_appointments: List[str] = []


class Appointment(BaseModel):
    id: str
    patient_id: str
    doctor_id: str
    date: str  # YYYY-MM-DD
    time: str  # HH:MM
    status: AppointmentStatus = AppointmentStatus.BOOKED


class BookAppointmentRequest(BaseModel):
    patient_id: str
    doctor_id: str
    date: str
    time: str


class RescheduleRequest(BaseModel):
    new_date: str
    new_time: str


class CampaignEvent(BaseModel):
    id: str
    patient_name: str
    phone: str
    doctor_name: str
    language: str
    campaign_type: str = "reminder"  # reminder, follow_up, vaccination


# ── PostgreSQL DDL Reference ─────────────────────────────
POSTGRES_DDL = """
-- Appointments Table
CREATE TABLE IF NOT EXISTS appointments (
    id              VARCHAR(64) PRIMARY KEY,
    patient_id      VARCHAR(64) NOT NULL REFERENCES patients(patient_id),
    doctor_id       VARCHAR(64) NOT NULL REFERENCES doctor_schedule(doctor_id),
    date            DATE NOT NULL,
    time            TIME NOT NULL,
    status          VARCHAR(20) DEFAULT 'booked'
        CHECK (status IN ('booked', 'cancelled', 'attended', 'no_show')),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(doctor_id, date, time, status)  -- Prevent double booking
);

-- Doctor Schedule Table
CREATE TABLE IF NOT EXISTS doctor_schedule (
    doctor_id       VARCHAR(64) PRIMARY KEY,
    name            VARCHAR(128) NOT NULL,
    specialty       VARCHAR(128),
    available_slots TEXT[]  -- Array of HH:MM time slots
);

-- Patients Table
CREATE TABLE IF NOT EXISTS patients (
    patient_id          VARCHAR(64) PRIMARY KEY,
    name                VARCHAR(128) NOT NULL,
    phone               VARCHAR(20),
    preferred_language  VARCHAR(20) DEFAULT 'English'
        CHECK (preferred_language IN ('English', 'Hindi', 'Tamil')),
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Latency Logs Table
CREATE TABLE IF NOT EXISTS latency_logs (
    id              SERIAL PRIMARY KEY,
    session_id      VARCHAR(128),
    stt_ms          FLOAT,
    lang_detect_ms  FLOAT,
    llm_ms          FLOAT,
    tts_ms          FLOAT,
    total_ms        FLOAT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Campaign Events Table
CREATE TABLE IF NOT EXISTS campaign_events (
    id              VARCHAR(64) PRIMARY KEY,
    patient_name    VARCHAR(128),
    phone           VARCHAR(20),
    doctor_name     VARCHAR(128),
    language        VARCHAR(20),
    campaign_type   VARCHAR(20) DEFAULT 'reminder',
    status          VARCHAR(20) DEFAULT 'pending',
    scheduled_at    TIMESTAMP,
    completed_at    TIMESTAMP,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_appointments_doctor_date ON appointments(doctor_id, date);
CREATE INDEX idx_appointments_patient ON appointments(patient_id);
CREATE INDEX idx_latency_session ON latency_logs(session_id);
"""
