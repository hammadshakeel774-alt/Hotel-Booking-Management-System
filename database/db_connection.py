
import sqlite3
import os
from datetime import date, timedelta

from config import DATABASE_PATH, DATABASE_DIR


def get_db():
    os.makedirs(DATABASE_DIR, exist_ok=True)

    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")

    return db


def init_db():

    db = get_db()

    try:

        db.executescript("""

        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT UNIQUE NOT NULL,
            room_type TEXT NOT NULL,
            floor INTEGER NOT NULL DEFAULT 1,
            capacity INTEGER NOT NULL DEFAULT 1,
            price REAL NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Available'
        );

        CREATE TABLE IF NOT EXISTS guests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT DEFAULT '',
            cnic TEXT DEFAULT '',
            address TEXT DEFAULT '',
            gender TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guest_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,
            guests_count INTEGER NOT NULL DEFAULT 1,
            total_amount REAL NOT NULL DEFAULT 0,
            extra_charges REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Booked',
            FOREIGN KEY (guest_id) REFERENCES guests(id),
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        );

        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER NOT NULL,
            invoice_date TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (booking_id) REFERENCES bookings(id)
        );

        """)

        seed_rooms(db)
        seed_guests(db)
        seed_bookings(db)

        db.commit()

        print("Database initialized successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def seed_rooms(db):

    rooms = [
        ("101", "Single", 1, 1, 3000, "Standard single room"),
        ("102", "Single", 1, 1, 3000, "Standard single room"),
        ("103", "Double", 1, 2, 4500, "Comfortable double room"),
        ("104", "Double", 1, 2, 4500, "Comfortable double room"),
        ("105", "Deluxe", 1, 2, 6500, "Deluxe room"),
        ("106", "Deluxe", 1, 2, 6500, "Deluxe room"),
        ("107", "Suite", 1, 4, 10000, "Luxury suite"),
        ("108", "Single", 1, 1, 3200, "Standard single room"),
        ("201", "Double", 2, 2, 4800, "Double room"),
        ("202", "Double", 2, 2, 4800, "Double room"),
        ("203", "Deluxe", 2, 2, 7000, "Deluxe room"),
        ("204", "Deluxe", 2, 2, 7000, "Deluxe room"),
        ("205", "Suite", 2, 4, 12000, "Luxury suite"),
        ("206", "Single", 2, 1, 3500, "Single room"),
        ("207", "Double", 2, 2, 5000, "Double room"),
        ("301", "Suite", 3, 4, 14000, "Premium suite"),
        ("302", "Deluxe", 3, 2, 7500, "Deluxe room"),
        ("303", "Double", 3, 2, 5200, "Double room"),
        ("304", "Single", 3, 1, 3800, "Single room"),
        ("305", "Suite", 3, 4, 15000, "Premium suite")
    ]

    for room in rooms:

        db.execute("""
            INSERT OR IGNORE INTO rooms
            (room_number, room_type, floor, capacity, price, description, status)
            VALUES (?, ?, ?, ?, ?, ?, 'Available')
        """, room)


def seed_guests(db):

    first_names = [
        "Ali", "Ahmed", "Usman", "Hamza", "Hassan",
        "Bilal", "Abdullah", "Zain", "Ayesha", "Fatima",
        "Sara", "Zainab", "Hira", "Maryam", "Noor",
        "Umar", "Danish", "Saad", "Talha", "Farhan",
        "Areeba", "Maham", "Hammad", "Ibrahim", "Haseeb",
        "Muneeb", "Arslan", "Laiba", "Iqra", "Anaya"
    ]

    last_names = [
        "Khan", "Malik", "Ahmed", "Raza", "Shah",
        "Hussain", "Iqbal", "Butt", "Sheikh", "Ali",
        "Chaudhry", "Siddiqui", "Qureshi", "Mirza",
        "Abbasi", "Javed", "Akhtar", "Aslam"
    ]

    cities = [
        "Lahore", "Karachi", "Islamabad", "Multan",
        "Faisalabad", "Rawalpindi", "Sialkot",
        "Gujranwala", "Peshawar", "Quetta"
    ]

    for i in range(1, 181):

        email = f"demo.guest{i:03d}@example.com"

        exists = db.execute(
            "SELECT id FROM guests WHERE email = ?",
            (email,)
        ).fetchone()

        if exists:
            continue

        name = (
            first_names[(i - 1) % len(first_names)]
            + " "
            + last_names[(i - 1) % len(last_names)]
        )

        gender = "Female" if i % 3 == 0 else "Male"

        db.execute("""
            INSERT INTO guests
            (name, phone, email, cnic, address, gender)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name,
            f"0300{1000000 + i}",
            email,
            f"DEMO-GUEST-{i:03d}",
            cities[(i - 1) % len(cities)],
            gender
        ))

    print("180 demo guests ready.")


def seed_bookings(db):

    today = date.today()

    rooms = db.execute("""
        SELECT id, price
        FROM rooms
        ORDER BY id
    """).fetchall()

    guests = db.execute("""
        SELECT id
        FROM guests
        WHERE email LIKE 'demo.guest%@example.com'
        ORDER BY email
    """).fetchall()

    used_guests = {
        row["guest_id"]
        for row in db.execute("""
            SELECT guest_id
            FROM bookings
            WHERE guest_id IN (
                SELECT id FROM guests
                WHERE email LIKE 'demo.guest%@example.com'
            )
        """).fetchall()
    }

    added = 0
    room_count = len(rooms)

    if room_count == 0:
        print("No rooms available for demo bookings.")
        return

    for i, guest in enumerate(guests[:180]):

        if guest["id"] in used_guests:
            continue

        if i < 60:
            status = "Checked Out"
            check_in = today - timedelta(days=60 + i)
            check_out = check_in + timedelta(days=2 + i % 3)

        elif i < 60 + min(20, room_count):
            status = "Checked In"
            check_in = today
            check_out = today + timedelta(days=2 + i % 3)

        else:
            status = "Booked"
            future_index = i - 60 - min(20, room_count)
            check_in = today + timedelta(
                days=3 + (future_index // room_count) * 3
            )
            check_out = check_in + timedelta(days=2)

        selected_room = None

        for room in rooms:

            conflict = db.execute("""
                SELECT id
                FROM bookings
                WHERE room_id = ?
                AND status IN ('Booked', 'Checked In')
                AND check_in < ?
                AND check_out > ?
                LIMIT 1
            """, (
                room["id"],
                check_out.isoformat(),
                check_in.isoformat()
            )).fetchone()

            if not conflict:
                selected_room = room
                break

        if selected_room is None and status == "Booked":

            for extra_days in range(3, 366, 3):

                new_in = check_in + timedelta(days=extra_days)
                new_out = check_out + timedelta(days=extra_days)

                for room in rooms:

                    conflict = db.execute("""
                        SELECT id
                        FROM bookings
                        WHERE room_id = ?
                        AND status IN ('Booked', 'Checked In')
                        AND check_in < ?
                        AND check_out > ?
                        LIMIT 1
                    """, (
                        room["id"],
                        new_out.isoformat(),
                        new_in.isoformat()
                    )).fetchone()

                    if not conflict:
                        selected_room = room
                        check_in = new_in
                        check_out = new_out
                        break

                if selected_room:
                    break

        if selected_room is None:
            print("Room unavailable for guest:", i + 1)
            continue

        nights = (check_out - check_in).days
        amount = nights * selected_room["price"]

        cursor = db.execute("""
            INSERT INTO bookings (
                guest_id, room_id, check_in, check_out,
                guests_count, total_amount, extra_charges, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            guest["id"],
            selected_room["id"],
            check_in.isoformat(),
            check_out.isoformat(),
            2,
            amount,
            0,
            status
        ))

        if status == "Checked Out":

            db.execute("""
                INSERT INTO invoices (
                    booking_id, invoice_date, amount
                )
                VALUES (?, ?, ?)
            """, (
                cursor.lastrowid,
                check_out.isoformat(),
                amount
            ))

        added += 1

    print("Demo bookings added:", added)
