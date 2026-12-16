
class Room:
    def __init__(self, room_number, room_type, floor,
                 capacity, price, description=""):
        self.room_number = room_number
        self.room_type = room_type
        self.floor = floor
        self.capacity = capacity
        self.price = price
        self.description = description

    def get_details(self):
        return {
            "room_number": self.room_number,
            "room_type": self.room_type,
            "floor": self.floor,
            "capacity": self.capacity,
            "price": self.price,
            "description": self.description
        }


class SingleRoom(Room):
    pass


class DoubleRoom(Room):
    pass


class SuiteRoom(Room):
    pass
