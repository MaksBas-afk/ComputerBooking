
import sqlite3

connection = sqlite3.connect("booking_new.db")
cursor = connection.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK (
            role IN ('student', 'teacher')
        )
    )
""")

connection.commit()
connection.close()

print("Таблица пользователей успешно создана!")
