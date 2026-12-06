
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs
import sqlite3


class Handler(SimpleHTTPRequestHandler):

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        data = self.rfile.read(length).decode("utf-8")
        booking = parse_qs(data)

        room = booking["room"][0]
        date = booking["date"][0]
        start = booking["start"][0]
        end = booking["end"][0]
        computer = booking["computer"][0]

        connection = sqlite3.connect("booking_new.db")
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.cursor()

        cursor.execute("""
            SELECT computers.id
            FROM computers
            JOIN rooms ON computers.room_id = rooms.id
            WHERE rooms.name = ?
            AND computers.number = ?
        """, (room, computer))

        result = cursor.fetchone()

        if result is None:
            connection.close()
            self.send_error(400, "Computer not found")
            return

        computer_id = result[0]

        if start >= end:
            connection.close()
            self.send_error(400, "Invalid time")
            return

        
        cursor.execute("""
            SELECT id FROM bookings
            WHERE computer_id = ?
            AND date = ?
            AND start < ?
            AND end > ?
        """, (computer_id, date, end, start))

        if cursor.fetchone() is not None:
            connection.close()

            self.send_response(409)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()

            self.wfile.write(
                "Компьютер уже занят на выбранное время!".encode("utf-8")
            )
            return


        cursor.execute("""
            INSERT INTO bookings
            (computer_id, date, start, end)
            VALUES (?, ?, ?, ?)
        """, (computer_id, date, start, end))

        connection.commit()
        connection.close()

        print("Бронирование сохранено!")

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

        self.wfile.write(
            "Место успешно забронировано!".encode("utf-8")
        )


server = HTTPServer(("localhost", 8000), Handler)

print("Сервер запущен: http://localhost:8000")

server.serve_forever()
