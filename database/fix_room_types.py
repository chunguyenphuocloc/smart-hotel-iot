import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "hotel_iot.db"


def add_column(cursor, table, column_def):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")
    except sqlite3.OperationalError as e:
        if "duplicate column name" not in str(e).lower():
            raise


def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    add_column(cursor, "Rooms", "PricePerNight REAL DEFAULT 50")
    add_column(cursor, "Rooms", "ImageUrl TEXT")
    add_column(cursor, "Rooms", "Capacity INTEGER DEFAULT 2")
    add_column(cursor, "Rooms", "Amenities TEXT")

    room_types = {
        "Standard": {
            "price": 50,
            "capacity": 2,
            "image": "https://images.unsplash.com/photo-1566665797739-1674de7a421a?w=1200",
            "amenities": "Wi-Fi, Air Conditioner, Smart Light, TV"
        },
        "Deluxe": {
            "price": 85,
            "capacity": 3,
            "image": "https://images.unsplash.com/photo-1590490360182-c33d57733427?w=1200",
            "amenities": "Wi-Fi, Air Conditioner, Smart Light, Smart Lock, TV, Mini Bar"
        },
        "VIP": {
            "price": 150,
            "capacity": 4,
            "image": "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?w=1200",
            "amenities": "Wi-Fi, Premium AC, Smart Room, Smart Lock, Mini Bar, Sofa, City View"
        }
    }

    cursor.execute("SELECT RoomID, RoomNumber FROM Rooms")
    rooms = cursor.fetchall()

    for room_id, room_number in rooms:
        last_two = int(str(room_number)[-2:])

        if 1 <= last_two <= 10:
            room_type = "Standard"
        elif 11 <= last_two <= 17:
            room_type = "Deluxe"
        else:
            room_type = "VIP"

        info = room_types[room_type]

        cursor.execute(
            """
            UPDATE Rooms
            SET RoomType = ?,
                PricePerNight = ?,
                Capacity = ?,
                ImageUrl = ?,
                Amenities = ?
            WHERE RoomID = ?
            """,
            (
                room_type,
                info["price"],
                info["capacity"],
                info["image"],
                info["amenities"],
                room_id
            )
        )

    conn.commit()
    conn.close()
    print("Room types fixed: Standard, Deluxe, VIP")


if __name__ == "__main__":
    main()