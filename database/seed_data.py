import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import random
import bcrypt

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "hotel_iot.db"


def hash_password(password: str) -> str:
    """
    Hash password using bcrypt for secure storage.
    """
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def clear_old_data(cursor):
    tables = [
        "Alerts",
        "UserSessions",
        "Users",
        "ActuatorStatus",
        "SensorReadings",
        "Actuators",
        "Sensors",
        "Bookings",
        "Staff",
        "Guests",
        "Rooms",
        "Floors",
    ]

    for table in tables:
        cursor.execute(f"DELETE FROM {table}")

    # Reset AUTOINCREMENT counters
    cursor.execute("DELETE FROM sqlite_sequence")


def seed_floors(cursor):
    for floor in range(1, 11):
        cursor.execute(
            """
            INSERT INTO Floors (FloorNumber, Description)
            VALUES (?, ?)
            """,
            (floor, f"Hotel floor {floor}")
        )


def seed_rooms(cursor):
    """
    10 floors, 20 rooms per floor = 200 rooms.
    Room numbers:
    Floor 1: 101 - 120
    Floor 2: 201 - 220
    ...
    Floor 10: 1001 - 1020
    """
    cursor.execute("SELECT FloorID, FloorNumber FROM Floors")
    floors = cursor.fetchall()

    for floor_id, floor_number in floors:
        for i in range(1, 21):
            room_number = f"{floor_number}{i:02d}"

            status = "Available"
            if random.random() < 0.25:
                status = "Occupied"
            elif random.random() < 0.10:
                status = "Cleaning"

            cursor.execute(
                """
                INSERT INTO Rooms (FloorID, RoomNumber, Status, RoomType, Description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    floor_id,
                    room_number,
                    status,
                    "Standard",
                    f"Room {room_number} on floor {floor_number}"
                )
            )


def seed_guests_staff_users(cursor):
    # Guests
    guest_data = [
        ("Nguyen Van A", "guest1@example.com", "N/A", "ID001"),
        ("Tran Thi B", "guest2@example.com", "N/A", "ID002"),
        ("Le Van C", "guest3@example.com", "N/A", "ID003"),
    ]

    for guest in guest_data:
        cursor.execute(
            """
            INSERT INTO Guests (FullName, Email, Phone, IdentificationNo)
            VALUES (?, ?, ?, ?)
            """,
            guest
        )

    # Staff
    staff_data = [
        ("Hotel Manager", "manager@example.com", "N/A", "Manager"),
        ("Reception Staff", "staff@example.com", "N/A", "Receptionist"),
    ]

    for staff in staff_data:
        cursor.execute(
            """
            INSERT INTO Staff (FullName, Email, Phone, Position)
            VALUES (?, ?, ?, ?)
            """,
            staff
        )

    # Users
    # Demo accounts:
    # admin / admin123
    # staff / staff123
    # guest / guest123
    cursor.execute(
        """
        INSERT INTO Users (Username, Email, PasswordHash, Role)
        VALUES (?, ?, ?, ?)
        """,
        ("admin", "admin@example.com", hash_password("DEMO_PASS_CHANGE_ME"), "Admin")
    )

    cursor.execute(
        """
        INSERT INTO Users (Username, Email, PasswordHash, Role, StaffID)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("staff", "staff@example.com", hash_password("DEMO_PASS_CHANGE_ME"), "Staff", 2)
    )

    cursor.execute(
        """
        INSERT INTO Users (Username, Email, PasswordHash, Role, GuestID)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("guest", "guest1@example.com", hash_password("DEMO_PASS_CHANGE_ME"), "Guest", 1)
    )


def seed_bookings(cursor):
    cursor.execute("SELECT GuestID FROM Guests LIMIT 3")
    guests = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT RoomID FROM Rooms WHERE Status = 'Occupied' LIMIT 3")
    rooms = [row[0] for row in cursor.fetchall()]

    now = datetime.now()

    for guest_id, room_id in zip(guests, rooms):
        cursor.execute(
            """
            INSERT INTO Bookings (GuestID, RoomID, CheckIn, CheckOut, BookingStatus)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                guest_id,
                room_id,
                now.strftime("%Y-%m-%d %H:%M:%S"),
                (now + timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"),
                "Active"
            )
        )


def seed_sensors_and_actuators(cursor):
    """
    Each room has 10 logical IoT nodes:
    6 sensors:
      1. temperature
      2. humidity
      3. light
      4. motion
      5. smoke
      6. door
    4 actuators:
      7. led1 / room light
      8. led2 / alarm indicator
      9. ac
      10. smart_lock

    Room 101 is the physical prototype.
    Other rooms are virtual/simulated.
    """

    sensor_templates = [
        ("temperature", "Temperature Sensor", "°C"),
        ("humidity", "Humidity Sensor", "%"),
        ("light", "Light Intensity Sensor", "lux"),
        ("motion", "PIR Motion Sensor", "state"),
        ("smoke", "Smoke Sensor", "ppm"),
        ("door", "Door Sensor", "state"),
    ]

    actuator_templates = [
        ("led1", "Room Light LED", 0.1),
        ("led2", "Alarm Status LED", 0.1),
        ("ac", "Air Conditioner", 12.0),
        ("smart_lock", "Smart Door Lock", 2.5),
    ]

    cursor.execute("SELECT RoomID, RoomNumber FROM Rooms")
    rooms = cursor.fetchall()

    for room_id, room_number in rooms:
        is_physical = 1 if room_number in ["101", "102", "103", "104"] else 0

        for sensor_type, sensor_name, unit in sensor_templates:
            cursor.execute(
                """
                INSERT INTO Sensors
                (RoomID, SensorType, SensorName, Location, IsPhysical, Status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    room_id,
                    sensor_type,
                    f"{room_number} {sensor_name}",
                    f"Room {room_number}",
                    is_physical,
                    "Active"
                )
            )

        for actuator_type, actuator_name, power_rating in actuator_templates:
            cursor.execute(
                """
                INSERT INTO Actuators
                (RoomID, ActuatorType, ActuatorName, Location, CurrentStatus, PowerRating, IsPhysical)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    room_id,
                    actuator_type,
                    f"{room_number} {actuator_name}",
                    f"Room {room_number}",
                    "OFF",
                    power_rating,
                    is_physical
                )
            )


def generate_sensor_value(sensor_type):
    if sensor_type == "temperature":
        return round(random.uniform(22, 32), 2), "°C"
    if sensor_type == "humidity":
        return round(random.uniform(45, 85), 2), "%"
    if sensor_type == "light":
        return round(random.uniform(100, 900), 2), "lux"
    if sensor_type == "motion":
        return random.choice([0, 1]), "state"
    if sensor_type == "smoke":
        return round(random.uniform(0, 80), 2), "ppm"
    if sensor_type == "door":
        return random.choice([0, 1]), "state"

    return 0, "unknown"


def seed_sample_readings(cursor):
    """
    Insert a small amount of sample historical data.
    Not too much, because simulator will generate real-time data later.
    """

    cursor.execute("SELECT SensorID, SensorType FROM Sensors")
    sensors = cursor.fetchall()

    now = datetime.now()

    for sensor_id, sensor_type in sensors:
        for i in range(3):
            value, unit = generate_sensor_value(sensor_type)
            timestamp = now - timedelta(minutes=10 - i * 5)

            cursor.execute(
                """
                INSERT INTO SensorReadings (SensorID, Timestamp, Value, Unit)
                VALUES (?, ?, ?, ?)
                """,
                (
                    sensor_id,
                    timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    value,
                    unit
                )
            )


def seed_actuator_status(cursor):
    cursor.execute("SELECT ActuatorID, PowerRating FROM Actuators")
    actuators = cursor.fetchall()

    now = datetime.now()

    for actuator_id, power_rating in actuators:
        status = random.choice(["ON", "OFF"])
        on_time = random.randint(0, 120) if status == "ON" else 0
        power_consumption = power_rating if status == "ON" else 0
        energy = power_consumption * (on_time / 3600)

        cursor.execute(
            """
            INSERT INTO ActuatorStatus
            (ActuatorID, Timestamp, Status, PowerConsumption, OnTime, Energy)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                actuator_id,
                now.strftime("%Y-%m-%d %H:%M:%S"),
                status,
                power_consumption,
                on_time,
                energy
            )
        )


def main():
    conn = connect_db()
    cursor = conn.cursor()

    clear_old_data(cursor)

    seed_floors(cursor)
    seed_rooms(cursor)
    seed_guests_staff_users(cursor)
    seed_bookings(cursor)
    seed_sensors_and_actuators(cursor)
    seed_sample_readings(cursor)
    seed_actuator_status(cursor)

    conn.commit()
    conn.close()

    print("Seed data created successfully.")
    print("Database:", DB_PATH)
    print("Scale: 10 floors, 200 rooms, 6 sensors + 4 actuators per room")
    print("Physical prototype room: Room 101")
    print("Demo accounts:")
    print("  admin / admin123")
    print("  staff / staff123")
    print("  guest / guest123")


if __name__ == "__main__":
    main()