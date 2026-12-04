
import sqlite3

connection = sqlite3.connect("booking.db")

cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room INTEGER NOT NULL,
    date TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    computer INTEGER NOT NULL
)
""")

connection.commit()
connection.close()

print("База данных успешно создана")
