import { Appointment, Doctor, Patient } from '../models/types';
import fs from 'fs';
import path from 'path';

const DATA_DIR = path.join(__dirname, '../../data');
if (!fs.existsSync(DATA_DIR)) {
    fs.mkdirSync(DATA_DIR, { recursive: true });
}

const APPOINTMENTS_FILE = path.join(DATA_DIR, 'appointments.json');
const DOCTORS_FILE = path.join(DATA_DIR, 'doctors.json');
const PATIENTS_FILE = path.join(DATA_DIR, 'patients.json');

export class AppointmentService {
    private appointments: Appointment[] = [];
    private doctors: Doctor[] = [];
    private patients: Patient[] = [];

    constructor() {
        this.loadData();
        if (this.doctors.length === 0) {
            this.seedInitialData();
        }
    }

    private loadData() {
        if (fs.existsSync(APPOINTMENTS_FILE)) {
            this.appointments = JSON.parse(fs.readFileSync(APPOINTMENTS_FILE, 'utf-8'));
        }
        if (fs.existsSync(DOCTORS_FILE)) {
            this.doctors = JSON.parse(fs.readFileSync(DOCTORS_FILE, 'utf-8'));
        }
        if (fs.existsSync(PATIENTS_FILE)) {
            this.patients = JSON.parse(fs.readFileSync(PATIENTS_FILE, 'utf-8'));
        }
    }

    private saveData() {
        fs.writeFileSync(APPOINTMENTS_FILE, JSON.stringify(this.appointments, null, 2));
        fs.writeFileSync(DOCTORS_FILE, JSON.stringify(this.doctors, null, 2));
        fs.writeFileSync(PATIENTS_FILE, JSON.stringify(this.patients, null, 2));
    }

    private seedInitialData() {
        this.doctors = [
            { id: 'd1', name: 'Dr. Sharma', specialty: 'Cardiologist', availableSlots: ['10:00', '11:00', '14:00', '15:00'] },
            { id: 'd2', name: 'Dr. Patel', specialty: 'Dermatologist', availableSlots: ['09:00', '10:00', '13:00', '16:00'] },
            { id: 'd3', name: 'Dr. Krishnan', specialty: 'General Physician', availableSlots: ['10:30', '11:30', '14:30', '15:30'] }
        ];

        this.patients = [
            { id: 'p101', name: 'Default Patient', phone: '+91 9999999999', preferredLanguage: 'English', history: [] },
        ];

        this.saveData();
    }

    public getDoctors() {
        return this.doctors;
    }

    public getAppointments() {
        return this.appointments;
    }

    public getAppointmentById(id: string): Appointment | undefined {
        return this.appointments.find(a => a.id === id);
    }

    public checkAvailability(doctorId: string, date: string, time: string): boolean {
        // Check for double booking
        const conflict = this.appointments.find(a =>
            a.doctorId === doctorId &&
            a.date === date &&
            a.time === time &&
            a.status === 'booked'
        );
        if (conflict) return false;

        // Check if doctor works at that time
        const doctor = this.doctors.find(d => d.id === doctorId);
        if (!doctor || !doctor.availableSlots.includes(time)) return false;

        // Reject past dates
        const requested = new Date(`${date}T${time}:00`);
        if (requested < new Date()) return false;

        return true;
    }

    public bookAppointment(patientId: string, doctorId: string, date: string, time: string): Appointment | string {
        // Check if doctor exists
        const doctor = this.doctors.find(d => d.id === doctorId);
        if (!doctor) {
            return 'Doctor not found.';
        }

        // Check if time slot is within doctor's schedule
        if (!doctor.availableSlots.includes(time)) {
            return `Doctor is not available at ${time}. Available slots: ${doctor.availableSlots.join(', ')}`;
        }

        // Reject past dates
        const requested = new Date(`${date}T${time}:00`);
        if (requested < new Date()) {
            return 'Cannot book appointments in the past.';
        }

        // Check for double booking
        if (!this.checkAvailability(doctorId, date, time)) {
            return 'Slot already booked.';
        }

        const newAppointment: Appointment = {
            id: `app_${Date.now()}`,
            patientId,
            doctorId,
            date,
            time,
            status: 'booked'
        };

        this.appointments.push(newAppointment);
        this.saveData();
        return newAppointment;
    }

    public cancelAppointment(appointmentId: string): boolean {
        const index = this.appointments.findIndex(a => a.id === appointmentId);
        if (index !== -1) {
            this.appointments[index].status = 'cancelled';
            this.saveData();
            return true;
        }
        return false;
    }

    public getAvailableSlots(doctorId: string, date: string): string[] {
        const doctor = this.doctors.find(d => d.id === doctorId);
        if (!doctor) return [];

        return doctor.availableSlots.filter(slot => this.checkAvailability(doctorId, date, slot));
    }

    public rescheduleAppointment(appointmentId: string, newDate: string, newTime: string): Appointment | string {
        const appointment = this.appointments.find(a => a.id === appointmentId);
        if (!appointment) return 'Appointment not found.';

        if (appointment.status === 'cancelled') return 'Cannot reschedule a cancelled appointment.';

        // Temporarily set status to cancelled to check availability for the new slot correctly
        const oldStatus = appointment.status;
        appointment.status = 'cancelled';

        if (!this.checkAvailability(appointment.doctorId, newDate, newTime)) {
            appointment.status = oldStatus; // reset
            return 'New slot not available.';
        }

        appointment.date = newDate;
        appointment.time = newTime;
        appointment.status = 'booked';
        this.saveData();
        return appointment;
    }
}
