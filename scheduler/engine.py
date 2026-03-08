import json
from datetime import datetime, timedelta

def get_slots(start_h, end_h):
    slots = []
    curr = datetime.strptime(f"{start_h}:00", "%H:%M")
    end = datetime.strptime(f"{end_h}:00", "%H:%M")
    while curr < end:
        slots.append(curr.strftime("%H:%M"))
        curr += timedelta(hours=1)
    return slots

# For the assignment, we will use a static mapping of doctors
DOCTORS = {
    "d1": {"name": "Dr. Sharma", "slots": get_slots(10, 16)},
    "d2": {"name": "Dr. Patel", "slots": get_slots(9, 17)},
    "d3": {"name": "Dr. Krishnan", "slots": get_slots(10, 18)},
}

def is_valid_booking(doctor_id, date, time, existing_appointments):
    if doctor_id not in DOCTORS:
        return False, "Doctor not found"
    
    if time not in DOCTORS[doctor_id]["slots"]:
        return False, "Doctor not available at this time"
    
    for app in existing_appointments:
        if app["doctor_id"] == doctor_id and app["date"] == date and app["time"] == time and app["status"] == "booked":
            return False, "Slot already booked"
            
    return True, "Valid"

if __name__ == "__main__":
    print("Scheduling Engine Logic Loaded")
