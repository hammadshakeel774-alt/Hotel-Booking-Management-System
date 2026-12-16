
import sqlite3
from datetime import date
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, abort
)
from config import DATABASE_PATH, SECRET_KEY
from database.db_connection import init_db, get_db

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ---------------- OOP MODELS ----------------

class Room:
    def __init__(self, room_number, room_type, floor, capacity,
                 price, description=""):
        self.room_number = room_number
        self.room_type = room_type
        self.floor = floor
        self.capacity = capacity
        self.price = price
        self.description = description


class Guest:
    def __init__(self, name, phone, email="", cnic="",
                 address="", gender=""):
        self.name = name
        self.phone = phone
        self.email = email
        self.cnic = cnic
        self.address = address
        self.gender = gender


class Booking:
    def __init__(self, guest_id, room_id, check_in, check_out,
                 guests_count=1):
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
            raise ValueError("Check-out must be after check-in.")
        return nights * price


# ---------------- DATABASE HELPERS ----------------

def query_db(query, params=(), one=False):
    db = get_db()
    result = db.execute(query, params).fetchall()
    db.close()
    return (result[0] if result else None) if one else result


def room_available(room_id, check_in, check_out, exclude_id=None):
    db = get_db()

    sql = """
        SELECT COUNT(*) FROM bookings
        WHERE room_id=?
        AND status IN ('Booked', 'Checked In')
        AND check_in < ?
        AND check_out > ?
    """
    params = [room_id, check_out, check_in]

    if exclude_id is not None:
        sql += " AND id != ?"
        params.append(exclude_id)

    count = db.execute(sql, params).fetchone()[0]
    db.close()
    return count == 0


def get_room_status(room):
    if room["status"] == "Maintenance":
        return "Maintenance"

    today = date.today().isoformat()

    active = query_db("""
        SELECT id FROM bookings
        WHERE room_id=?
        AND status='Checked In'
        AND check_in <= ? AND check_out > ?
        LIMIT 1
    """, (room["id"], today, today), one=True)

    return "Occupied" if active else "Available"


# ---------------- DASHBOARD ----------------

@app.route("/")
@app.route("/dashboard")
def dashboard():
    today = date.today().isoformat()

    total_rooms = query_db(
        "SELECT COUNT(*) FROM rooms", one=True
    )
    available = query_db("""
        SELECT COUNT(*) FROM rooms r
        WHERE r.status != 'Maintenance'
        AND NOT EXISTS (
            SELECT 1 FROM bookings b
            WHERE b.room_id=r.id
            AND b.status='Checked In'
            AND b.check_in <= ? AND b.check_out > ?
        )
    """, (today, today), one=True)

    occupied = query_db("""
        SELECT COUNT(*) FROM rooms r
        WHERE EXISTS (
            SELECT 1 FROM bookings b
            WHERE b.room_id=r.id
            AND b.status='Checked In'
            AND b.check_in <= ? AND b.check_out > ?
        )
    """, (today, today), one=True)

    maintenance = query_db(
        "SELECT COUNT(*) FROM rooms WHERE status='Maintenance'",
        one=True
    )

    guests = query_db("SELECT COUNT(*) FROM guests", one=True)
    bookings = query_db("SELECT COUNT(*) FROM bookings", one=True)

    revenue = query_db("""
        SELECT COALESCE(SUM(amount),0) FROM invoices
    """, one=True)

    recent = query_db("""
        SELECT b.*, g.name AS guest_name, r.room_number
        FROM bookings b
        JOIN guests g ON g.id=b.guest_id
        JOIN rooms r ON r.id=b.room_id
        ORDER BY b.id DESC LIMIT 6
    """)

    return render_template(
        "dashboard.html",
        total_rooms=total_rooms[0],
        available=available[0],
        occupied=occupied[0],
        maintenance=maintenance[0],
        guests=guests[0],
        bookings=bookings[0],
        revenue=revenue[0],
        recent=recent
    )


# ---------------- ROOM MANAGEMENT ----------------

@app.route("/rooms")
def rooms():
    records = query_db("SELECT * FROM rooms ORDER BY room_number")
    return render_template("rooms.html", rooms=records,
                           get_room_status=get_room_status)


@app.route("/rooms/add", methods=["GET", "POST"])
def add_room():
    if request.method == "POST":
        try:
            room = Room(
                request.form["room_number"].strip(),
                request.form["room_type"],
                int(request.form["floor"]),
                int(request.form["capacity"]),
                float(request.form["price"]),
                request.form.get("description", "").strip()
            )

            if not room.room_number or room.capacity < 1 or room.price <= 0:
                raise ValueError("Please enter valid room information.")

            db = get_db()
            db.execute("""
                INSERT INTO rooms
                (room_number, room_type, floor, capacity, price,
                 description, status)
                VALUES (?, ?, ?, ?, ?, ?, 'Available')
            """, (
                room.room_number, room.room_type, room.floor,
                room.capacity, room.price, room.description
            ))
            db.commit()
            db.close()
            flash("Room added successfully!", "success")
            return redirect(url_for("rooms"))

        except sqlite3.IntegrityError:
            flash("This room number already exists.", "danger")
        except (ValueError, TypeError) as e:
            flash(str(e), "danger")

    return render_template("add_room.html", room=None)


@app.route("/rooms/edit/<int:room_id>", methods=["GET", "POST"])
def edit_room(room_id):
    room = query_db("SELECT * FROM rooms WHERE id=?", (room_id,), one=True)
    if not room:
        abort(404)

    if request.method == "POST":
        try:
            number = request.form["room_number"].strip()
            room_type = request.form["room_type"]
            floor = int(request.form["floor"])
            capacity = int(request.form["capacity"])
            price = float(request.form["price"])
            description = request.form.get("description", "").strip()
            status = request.form["status"]

            if not number or capacity < 1 or price <= 0:
                raise ValueError("Enter valid room details.")

            db = get_db()
            db.execute("""
                UPDATE rooms SET room_number=?, room_type=?, floor=?,
                capacity=?, price=?, description=?, status=?
                WHERE id=?
            """, (number, room_type, floor, capacity, price,
                  description, status, room_id))
            db.commit()
            db.close()
            flash("Room updated successfully!", "success")
            return redirect(url_for("rooms"))

        except sqlite3.IntegrityError:
            flash("Room number already exists.", "danger")
        except (ValueError, TypeError) as e:
            flash(str(e), "danger")

    return render_template("add_room.html", room=room)


@app.route("/rooms/delete/<int:room_id>", methods=["POST"])
def delete_room(room_id):
    db = get_db()
    history = db.execute(
        "SELECT id FROM bookings WHERE room_id=? LIMIT 1",
        (room_id,)
    ).fetchone()

    if history:
        flash("Room has booking history. It cannot be deleted.", "danger")
    else:
        db.execute("DELETE FROM rooms WHERE id=?", (room_id,))
        db.commit()
        flash("Room deleted successfully.", "success")

    db.close()
    return redirect(url_for("rooms"))


# ---------------- GUEST MANAGEMENT ----------------

@app.route("/guests")
def guests():
    records = query_db("SELECT * FROM guests ORDER BY id DESC")
    return render_template("guests.html", guests=records)


@app.route("/guests/add", methods=["GET", "POST"])
def add_guest():
    if request.method == "POST":
        guest = Guest(
            request.form["name"].strip(),
            request.form["phone"].strip(),
            request.form.get("email", "").strip(),
            request.form.get("cnic", "").strip(),
            request.form.get("address", "").strip(),
            request.form.get("gender", "")
        )

        if not guest.name or not guest.phone:
            flash("Name and phone are required.", "danger")
            return render_template("add_guest.html", guest=None)

        db = get_db()
        db.execute("""
            INSERT INTO guests (name, phone, email, cnic, address, gender)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (guest.name, guest.phone, guest.email, guest.cnic,
              guest.address, guest.gender))
        db.commit()
        db.close()
        flash("Guest registered successfully!", "success")
        return redirect(url_for("guests"))

    return render_template("add_guest.html", guest=None)


@app.route("/guests/edit/<int:guest_id>", methods=["GET", "POST"])
def edit_guest(guest_id):
    guest = query_db("SELECT * FROM guests WHERE id=?",
                     (guest_id,), one=True)
    if not guest:
        abort(404)

    if request.method == "POST":
        data = request.form
        if not data["name"].strip() or not data["phone"].strip():
            flash("Name and phone are required.", "danger")
            return render_template("add_guest.html", guest=guest)

        db = get_db()
        db.execute("""
            UPDATE guests SET name=?, phone=?, email=?, cnic=?,
            address=?, gender=? WHERE id=?
        """, (data["name"].strip(), data["phone"].strip(),
              data.get("email", ""), data.get("cnic", ""),
              data.get("address", ""), data.get("gender", ""), guest_id))
        db.commit()
        db.close()
        flash("Guest updated successfully!", "success")
        return redirect(url_for("guests"))

    return render_template("add_guest.html", guest=guest)


@app.route("/guests/delete/<int:guest_id>", methods=["POST"])
def delete_guest(guest_id):
    db = get_db()
    history = db.execute(
        "SELECT id FROM bookings WHERE guest_id=? LIMIT 1",
        (guest_id,)
    ).fetchone()

    if history:
        flash("Guest has booking history and cannot be deleted.", "danger")
    else:
        db.execute("DELETE FROM guests WHERE id=?", (guest_id,))
        db.commit()
        flash("Guest deleted successfully.", "success")

    db.close()
    return redirect(url_for("guests"))


# ---------------- BOOKING MANAGEMENT ----------------

@app.route("/bookings")
def bookings():
    records = query_db("""
        SELECT b.*, g.name AS guest_name, r.room_number
        FROM bookings b
        JOIN guests g ON g.id=b.guest_id
        JOIN rooms r ON r.id=b.room_id
        ORDER BY b.id DESC
    """)
    return render_template("bookings.html", bookings=records)


@app.route("/bookings/add", methods=["GET", "POST"])
def add_booking():
    guests_list = query_db("SELECT * FROM guests ORDER BY name")
    rooms_list = query_db(
        "SELECT * FROM rooms WHERE status != 'Maintenance' ORDER BY room_number"
    )

    if request.method == "POST":
        db = get_db()
        try:
            booking = Booking(
                int(request.form["guest_id"]),
                int(request.form["room_id"]),
                request.form["check_in"],
                request.form["check_out"],
                int(request.form["guests_count"])
            )

            guest = db.execute(
                "SELECT id FROM guests WHERE id=?",
                (booking.guest_id,)
            ).fetchone()
            room = db.execute(
                "SELECT * FROM rooms WHERE id=?",
                (booking.room_id,)
            ).fetchone()

            if not guest or not room:
                raise ValueError("Please select a valid guest and room.")

            if booking.guests_count < 1 or booking.guests_count > room["capacity"]:
                raise ValueError("Guest count exceeds room capacity.")

            total = booking.calculate_total(room["price"])

            if booking.check_in < date.today().isoformat():
                raise ValueError("Check-in cannot be in the past.")

            if room["status"] == "Maintenance":
                raise ValueError("This room is under maintenance.")

            if not room_available(
                booking.room_id, booking.check_in, booking.check_out
            ):
                raise ValueError("Room is already booked for these dates.")

            db.execute("""
                INSERT INTO bookings
                (guest_id, room_id, check_in, check_out,
                 guests_count, total_amount, status)
                VALUES (?, ?, ?, ?, ?, ?, 'Booked')
            """, (
                booking.guest_id, booking.room_id, booking.check_in,
                booking.check_out, booking.guests_count, total
            ))
            db.commit()
            db.close()
            flash("Booking created successfully!", "success")
            return redirect(url_for("bookings"))

        except (ValueError, TypeError) as e:
            db.close()
            flash(str(e), "danger")
        except Exception:
            db.close()
            flash("Unable to create booking. Please check your details.", "danger")

    return render_template(
        "add_booking.html", guests=guests_list, rooms=rooms_list
    )


@app.route("/bookings/checkin/<int:booking_id>", methods=["POST"])
def checkin(booking_id):
    db = get_db()
    booking = db.execute(
        "SELECT * FROM bookings WHERE id=?", (booking_id,)
    ).fetchone()

    if not booking or booking["status"] != "Booked":
        flash("Booking cannot be checked in.", "danger")
    else:
        today = date.today().isoformat()

        if not (booking["check_in"] <= today < booking["check_out"]):
            flash("Check-in is only allowed on the booked dates.", "danger")
        elif not room_available(
            booking["room_id"], today, booking["check_out"], booking_id
        ):
            flash("Room is not available.", "danger")
        else:
            db.execute(
                "UPDATE bookings SET status='Checked In' WHERE id=?",
                (booking_id,)
            )
            db.commit()
            flash("Guest checked in successfully!", "success")

    db.close()
    return redirect(url_for("bookings"))


@app.route("/bookings/checkout/<int:booking_id>", methods=["POST"])
def checkout(booking_id):
    db = get_db()
    booking = db.execute(
        "SELECT * FROM bookings WHERE id=?", (booking_id,)
    ).fetchone()

    if not booking or booking["status"] != "Checked In":
        flash("This booking is not checked in.", "danger")
    else:
        amount = booking["total_amount"] + booking["extra_charges"]

        db.execute(
            "UPDATE bookings SET status='Checked Out' WHERE id=?",
            (booking_id,)
        )
        db.execute("""
            INSERT INTO invoices (booking_id, invoice_date, amount)
            VALUES (?, ?, ?)
        """, (booking_id, date.today().isoformat(), amount))
        db.commit()
        flash("Checkout completed and invoice generated!", "success")

    db.close()
    return redirect(url_for("bookings"))


@app.route("/bookings/cancel/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):
    db = get_db()
    booking = db.execute(
        "SELECT * FROM bookings WHERE id=?", (booking_id,)
    ).fetchone()

    if booking and booking["status"] == "Booked":
        db.execute(
            "UPDATE bookings SET status='Cancelled' WHERE id=?",
            (booking_id,)
        )
        db.commit()
        flash("Booking cancelled.", "success")
    else:
        flash("Only pending bookings can be cancelled.", "danger")

    db.close()
    return redirect(url_for("bookings"))


@app.route("/bookings/charges/<int:booking_id>", methods=["POST"])
def add_charges(booking_id):
    try:
        amount = float(request.form["extra_charges"])
        if amount < 0:
            raise ValueError

        db = get_db()
        result = db.execute("""
            UPDATE bookings SET extra_charges=extra_charges+?
            WHERE id=? AND status='Checked In'
        """, (amount, booking_id))
        db.commit()
        db.close()

        if result.rowcount:
            flash("Additional charges added.", "success")
        else:
            flash("Charges can only be added to checked-in bookings.", "danger")

    except (ValueError, TypeError):
        flash("Enter a valid charge amount.", "danger")

    return redirect(url_for("bookings"))


# ---------------- INVOICES ----------------

@app.route("/invoices")
def invoices():
    records = query_db("""
        SELECT i.*, g.name AS guest_name, r.room_number
        FROM invoices i
        JOIN bookings b ON b.id=i.booking_id
        JOIN guests g ON g.id=b.guest_id
        JOIN rooms r ON r.id=b.room_id
        ORDER BY i.id DESC
    """)
    return render_template("invoices.html", invoices=records)



if __name__ == "__main__":
    init_db()
    app.run(
        debug=True,
        use_reloader=False,
        threaded=True
    )

