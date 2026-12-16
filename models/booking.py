
from datetime import date


class Booking:
    def __init__(self, guest_id, room_id, check_in,
                 check_out, guests_count=1):
        self.guest_id = guest_id
        self.room_id = room_id
        self.check_in = check_in
        self.check_out = check_out
        self.guests_count = guests_count

    def calculate_total(self, price):
        start = date.fromisoformat(self.check_in)
        end = date.fromisoformat(self.check_out)
        nights = (end - start).days

        if nights <= 0:
            raise ValueError("Invalid booking dates.")

        return nights * price
