import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

db_path = BASE_DIR / "hotel_iot.db"
schema_path = BASE_DIR / "hotel_iot_schema.sql"

conn = sqlite3.connect(db_path)

with open(schema_path, "r", encoding="utf-8") as file:
    schema_sql = file.read()

conn.executescript(schema_sql)
conn.commit()
conn.close()

print("Database created successfully:", db_path)