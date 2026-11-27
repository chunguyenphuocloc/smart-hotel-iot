import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "hotel_iot.db"


def add_column(cursor, table, column_def):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")
        print(f"Added column: {column_def}")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print(f"Column already exists: {column_def}")
        else:
            raise


def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    add_column(cursor, "Rooms", "PricePerNight REAL DEFAULT 50")
    add_column(cursor, "Rooms", "ImageUrl TEXT")
    add_column(cursor, "Rooms", "Capacity INTEGER DEFAULT 2")
    add_column(cursor, "Rooms", "Amenities TEXT")

    room_types = [
        {
            "type": "Standard",
            "price": 50,
            "capacity": 2,
            "image": "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?w=1200",
            "amenities": "Wi-Fi, Air Conditioner, Smart Light, Smart Lock, TV"
        },
        {
            "type": "Deluxe",
            "price": 80,
            "capacity": 3,
            "image": "https://images.unsplash.com/photo-1566665797739-1674de7a421a?w=1200",
            "amenities": "Wi-Fi, Air Conditioner, Smart Light, Smart Lock, TV, Mini Bar"
        },
        {
            "type": "Suite",
            "price": 120,
            "capacity": 4,
            "image": "https://images.unsplash.com/photo-1590490360182-c33d57733427?w=1200",
            "amenities": "Wi-Fi, Air Conditioner, Smart Light, Smart Lock, TV, Mini Bar, Living Area"
        }
    ]

    cursor.execute("SELECT RoomID, RoomNumber FROM Rooms")
    rooms = cursor.fetchall()

    for room_id, room_number in rooms:
        room_int = int(room_number)

        if room_int % 10 in [1, 2, 3, 4]:
            info = room_types[0]
        elif room_int % 10 in [5, 6, 7]:
            info = room_types[1]
        else:
            info = room_types[2]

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
                info["type"],
                info["price"],
                info["capacity"],
                info["image"],
                info["amenities"],
                room_id
            )
        )

    conn.commit()
    conn.close()

    print("Room booking fields upgraded successfully.")


if __name__ == "__main__":
    main()