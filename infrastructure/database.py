import sqlite3


def get_connection():
    connection = sqlite3.connect("booking_new.db")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row

    return connection