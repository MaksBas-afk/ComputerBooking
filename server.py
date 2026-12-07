
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import sqlite3
import json


class Handler(SimpleHTTPRequestHandler):


    def do_GET(self):
        url = urlparse(self.path)

        if url.path == "/availability":
            params = parse_qs(url.query)

            if not all(key in params for key in ("room", "date", "start", "end")):
                self.send_error(400, "Missing parameters")
                return

            room = params["room"][0]
            date = params["date"][0]
            start = params["start"][0]
            end = params["end"][0]

            if start >= end:
                self.send_error(400, "Invalid time")
                return

            connection = sqlite3.connect("booking_new.db")
            cursor = connection.cursor()

            cursor.execute("""
                SELECT DISTINCT computers.number
                FROM bookings
                JOIN computers ON bookings.computer_id = computers.id
                JOIN rooms ON computers.room_id = rooms.id
                WHERE rooms.name = ?
                AND bookings.date = ?
                AND bookings.start < ?
                AND bookings.end > ?
            """, (room, date, end, start))

            occupied = [row[0] for row in cursor.fetchall()]

            connection.close()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            self.wfile.write(json.dumps(occupied).encode("utf-8"))

        elif url.path == "/bookings":
            connection = sqlite3.connect("booking_new.db")
            connection.row_factory = sqlite3.Row
            cursor = connection.cursor()

            cursor.execute("""
                SELECT
                    bookings.id,
                    rooms.name AS room,
                    computers.number AS computer,
                    bookings.date,
                    bookings.start,
                    bookings.end
                FROM bookings
                JOIN computers ON bookings.computer_id = computers.id
                JOIN rooms ON computers.room_id = rooms.id
                ORDER BY bookings.date, bookings.start
            """)

            bookings = [dict(row) for row in cursor.fetchall()]

            connection.close()

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()

            self.wfile.write(
                json.dumps(bookings).encode("utf-8")
            )


        else:
            super().do_GET()


    def do_POST(self):
        length = int(self.headers["Content-Length"])
        data = self.rfile.read(length).decode("utf-8")
        booking = parse_qs(data)


        if self.path == "/cancel":
            try:
                booking_id = int(booking["id"][0])
            except (KeyError, ValueError, IndexError):
                self.send_error(400, "Invalid booking ID")
                return

            connection = sqlite3.connect("booking_new.db")
            cursor = connection.cursor()

            cursor.execute("""
                DELETE FROM bookings
                WHERE id = ?
            """, (booking_id,))

            deleted = cursor.rowcount

            connection.commit()
            connection.close()

            if deleted == 0:
                self.send_error(404, "Booking not found")
                return

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            self.wfile.write(
                json.dumps({"success": True}).encode("utf-8")
            )
            return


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
