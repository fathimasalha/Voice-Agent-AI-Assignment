export interface Doctor {
  id: string;
  name: string;
  specialty: string;
  availableSlots: string[]; // e.g., ["2026-03-07T10:00:00Z", "2026-03-07T14:00:00Z"]
}

export interface Patient {
  id: string;
  name: string;
  phone: string;
  preferredLanguage: 'English' | 'Hindi' | 'Tamil';
  history: string[]; // Appointment IDs
}

export interface Appointment {
  id: string;
  patientId: string;
  doctorId: string;
  date: string; // ISO string
  time: string; // HH:mm
  status: 'booked' | 'cancelled' | 'attended';
}
