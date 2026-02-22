from datetime import datetime, timedelta

def generate_time_slots(start_hour=9, end_hour=17, interval_minutes=60):
    """
    Generate a list of time slots between start_hour and end_hour with interval_minutes.
    Example: ['09:00', '10:00', ..., '16:00']
    """
    slots = []
    current_time = datetime.strptime(f"{start_hour}:00", "%H:%M")
    end_time = datetime.strptime(f"{end_hour}:00", "%H:%M")

    while current_time < end_time:
        slots.append(current_time.strftime("%H:%M"))
        current_time += timedelta(minutes=interval_minutes)

    return slots

def get_available_slot(trainer_bookings, date):
    """
    Returns the first available time slot on a given date that is not already booked.
    """
    all_slots = generate_time_slots()
    booked_slots = [b["time"] for b in trainer_bookings if b["date"] == date]

    for slot in all_slots:
        if slot not in booked_slots:
            return slot
    return None
