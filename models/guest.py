
class Guest:
    def __init__(self, name, phone, email="", cnic="",
                 address="", gender=""):
        self.name = name
        self.phone = phone
        self.email = email
        self.cnic = cnic
        self.address = address
        self.gender = gender

    def get_details(self):
        return vars(self)
