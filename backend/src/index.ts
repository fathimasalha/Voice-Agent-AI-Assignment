import express from 'express';
import cors from 'cors';
import { AppointmentService } from './services/appointment.service';

const app = express();
app.use(cors());
app.use(express.json());

const appointmentService = new AppointmentService();

// Health Check
app.get('/health', (req, res) => {
    res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// Get Doctors
app.get('/api/doctors', (req, res) => {
    res.json(appointmentService.getDoctors());
});

// Check Availability
app.get('/api/doctors/:id/availability', (req, res) => {
    const { date } = req.query;
    const doctorId = req.params.id;
    if (!date) return res.status(400).json({ error: 'Date is required' });

    const slots = appointmentService.getAvailableSlots(doctorId, date as string);
    res.json({ doctorId, date, availableSlots: slots });
});

// Book Appointment (supports both camelCase and snake_case field names)
app.post('/api/appointments', (req, res) => {
    const patientId = req.body.patient_id || req.body.patientId;
    const doctorId = req.body.doctor_id || req.body.doctorId;
    const { date, time } = req.body;

    if (!patientId || !doctorId || !date || !time) {
        return res.status(400).json({ error: 'Missing required fields: patient_id, doctor_id, date, time' });
    }

    const result = appointmentService.bookAppointment(patientId, doctorId, date, time);
    if (typeof result === 'string') {
        // Booking failed — return error with alternative slots
        const alternatives = appointmentService.getAvailableSlots(doctorId, date);
        return res.status(409).json({
            error: result,
            suggestedAlternatives: alternatives,
            message: alternatives.length > 0
                ? `Slot not available. Try these alternatives: ${alternatives.join(', ')}`
                : 'No available slots for this doctor on this date.'
        });
    }
    res.status(201).json(result);
});

// Cancel Appointment
app.post('/api/appointments/:id/cancel', (req, res) => {
    const success = appointmentService.cancelAppointment(req.params.id);
    if (!success) return res.status(404).json({ error: 'Appointment not found' });
    res.json({ message: 'Cancelled successfully', appointmentId: req.params.id });
});

// Reschedule Appointment (supports both camelCase and snake_case)
app.post('/api/appointments/:id/reschedule', (req, res) => {
    const newDate = req.body.new_date || req.body.newDate;
    const newTime = req.body.new_time || req.body.newTime;

    if (!newDate || !newTime) {
        return res.status(400).json({ error: 'Missing required fields: new_date, new_time' });
    }

    const result = appointmentService.rescheduleAppointment(req.params.id, newDate, newTime);
    if (typeof result === 'string') {
        const appointment = appointmentService.getAppointmentById(req.params.id);
        const doctorId = appointment?.doctorId || '';
        const alternatives = doctorId ? appointmentService.getAvailableSlots(doctorId, newDate) : [];
        return res.status(409).json({
            error: result,
            suggestedAlternatives: alternatives,
        });
    }
    res.json(result);
});

// List Appointments
app.get('/api/appointments', (req, res) => {
    res.json(appointmentService.getAppointments());
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
    console.log(`Appointment Service running on port ${PORT}`);
});
