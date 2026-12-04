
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

        connection = sqlite3.connect("booking.db")
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO bookings
            (room, date, start, end, computer)
            VALUES (?, ?, ?, ?, ?)
        """, (room, date, start, end, computer))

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
