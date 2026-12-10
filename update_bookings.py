
import sqlite3

connection = sqlite3.connect("booking_new.db")
cursor = connection.cursor()

cursor.execute("PRAGMA foreign_keys = ON")
cursor.execute("PRAGMA table_info(bookings)")

columns = [column[1] for column in cursor.fetchall()]

if "user_id" not in columns:
    cursor.execute("""
        ALTER TABLE bookings
        ADD COLUMN user_id INTEGER REFERENCES users(id)
    """)

    print("Поле user_id успешно добавлено!")
else:
    print("Поле user_id уже существует!")

connection.commit()
connection.close()
