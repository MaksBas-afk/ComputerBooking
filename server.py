from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import sqlite3
import json
import hashlib
import hmac
import secrets
from http.cookies import SimpleCookie
from datetime import datetime, timedelta


def verify_password(password, stored_hash):
    salt, password_hash = stored_hash.split(":")

    new_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 600000
    ).hex()

    return hmac.compare_digest(new_hash, password_hash)


sessions = {}


class Handler(SimpleHTTPRequestHandler):

    def get_user(self):
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))

        if "session" not in cookie:
            return None

        token = cookie["session"].value

        return sessions.get(token)

        def do_HEAD(self):
            self.send_error(405, "Method not allowed")

    def do_GET(self):
        user = self.get_user()
        path = urlparse(self.path).path
        allowed_paths = (
            "/",
            "/me",
            "/register.html",
            "/index.html",
            "/admin.html",
            "/login.html",
            "/style.css",
            "/availability",
            "/bookings",
            "/logout",
            "/student.html",
            "/my-bookings",
        )

        if path not in allowed_paths:
            self.send_error(403, "Access denied")
            return
        if path in ("/", "/index.html", "/availability"):
            if user is None:
                self.send_response(303)
                self.send_header("Location", "/login.html")
                self.end_headers()
                return
        if path in ("/student.html", "/my-bookings"):
            if user is None:
                self.send_response(303)
                self.send_header("Location", "/login.html")
                self.end_headers()
                return

            if user["role"] != "student":
                self.send_error(403, "Access denied")
                return
        if path == "/logout":
            cookie = SimpleCookie()
            cookie.load(self.headers.get("Cookie", ""))

            if "session" in cookie:
                token = cookie["session"].value
                sessions.pop(token, None)

            self.send_response(303)

            self.send_header(
                "Set-Cookie", "session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
            )

            self.send_header("Location", "/login.html")
            self.end_headers()
            return

        if path in ("/admin.html", "/bookings"):
            if user is None:
                self.send_response(303)
                self.send_header("Location", "/login.html")
                self.end_headers()
                return

            if user["role"] != "teacher":
                self.send_error(403, "Access denied")
                return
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

            cursor.execute(
                """
                SELECT DISTINCT computers.number
                FROM bookings
                JOIN computers ON bookings.computer_id = computers.id
                JOIN rooms ON computers.room_id = rooms.id
                WHERE rooms.name = ?
                AND bookings.date = ?
                AND bookings.start < ?
                AND bookings.end > ?
            """,
                (room, date, end, start),
            )

            occupied = [row[0] for row in cursor.fetchall()]

            connection.close()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            self.wfile.write(json.dumps(occupied).encode("utf-8"))
        elif url.path == "/my-bookings":
            user = self.get_user()

            if user is None:
                self.send_error(401, "Unauthorized")
                return

            if user["role"] != "student":
                self.send_error(403, "Access denied")
                return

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
                    bookings.end,
                    CASE
                        WHEN datetime(bookings.date || ' ' || bookings.end)
                            <= datetime('now', 'localtime')
                        THEN 'Завершённое'
                        ELSE 'Активное'
                    END AS status
                FROM bookings
                JOIN computers ON bookings.computer_id = computers.id
                JOIN rooms ON computers.room_id = rooms.id
                WHERE bookings.user_id = ?
                ORDER BY bookings.date, bookings.start
            """, (user["user_id"],))

            bookings = [dict(row) for row in cursor.fetchall()]

            connection.close()

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()

            self.wfile.write(json.dumps(bookings).encode("utf-8"))
        elif url.path == "/me":
            user = self.get_user()

            if user is None:
                self.send_error(401, "Unauthorized")
                return

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()

            self.wfile.write(json.dumps({
                "username": user["username"]
            }).encode("utf-8"))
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
                    bookings.end,
                    users.username AS username,
                    CASE
                        WHEN datetime(bookings.date || ' ' || bookings.end)
                            <= datetime('now', 'localtime')
                        THEN 'Завершённое'
                        ELSE 'Активное'
                    END AS status
                FROM bookings
                JOIN computers ON bookings.computer_id = computers.id
                JOIN rooms ON computers.room_id = rooms.id
                LEFT JOIN users ON bookings.user_id = users.id
                ORDER BY bookings.date, bookings.start
            """)

            bookings = [dict(row) for row in cursor.fetchall()]

            connection.close()

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()

            self.wfile.write(json.dumps(bookings).encode("utf-8"))

        else:
            super().do_GET()

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        data = self.rfile.read(length).decode("utf-8")
        booking = parse_qs(data)

        if self.path == "/register":
            username = booking.get("username", [""])[0].strip()
            password = booking.get("password", [""])[0]
            confirm_password = booking.get("confirm_password", [""])[0]

            if not 3 <= len(username) <= 32:
                self.send_error(400, "Invalid username")
                return

            if not 8 <= len(password) <= 128:
                self.send_error(400, "Invalid password length")
                return

            if password != confirm_password:
                self.send_error(400, "Passwords do not match")
                return

            salt = secrets.token_hex(16)

            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(salt),
                600000
            ).hex()

            password_hash = salt + ":" + password_hash

            connection = sqlite3.connect("booking_new.db")
            cursor = connection.cursor()

            try:
                cursor.execute("""
                    INSERT INTO users
                    (username, password_hash, role)
                    VALUES (?, ?, ?)
                """, (username, password_hash, "student"))

                connection.commit()

            except sqlite3.IntegrityError:
                self.send_error(409, "Username already exists")
                return

            finally:
                connection.close()

            self.send_response(303)
            self.send_header("Location", "/login.html")
            self.end_headers()
            return


        if self.path == "/login":
            username = booking.get("username", [""])[0]
            password = booking.get("password", [""])[0]

            connection = sqlite3.connect("booking_new.db")
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT id, password_hash, role
                FROM users
                WHERE username = ?
            """,
                (username,),
            )

            user = cursor.fetchone()
            connection.close()

            if user is None or not verify_password(password, user[1]):
                self.send_response(401)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()

                self.wfile.write("""
                    <h1>Неверный логин или пароль</h1>
                    <a href="/login.html">Попробовать снова</a>
                """.encode("utf-8"))
                return

            token = secrets.token_hex(32)

            sessions[token] = {
                "user_id": user[0],
                "username": username,
                "role": user[2],
            }

            self.send_response(303)

            self.send_header(
                "Set-Cookie", f"session={token}; Path=/; HttpOnly; SameSite=Lax"
            )

            if user[2] == "teacher":
                self.send_header("Location", "/admin.html")
            else:
                self.send_header("Location", "/index.html")

            self.end_headers()
            return

        if self.path == "/cancel":
            user = self.get_user()

            if user is None:
                self.send_error(401, "Unauthorized")
                return

            try:
                booking_id = int(booking["id"][0])
            except (KeyError, ValueError, IndexError):
                self.send_error(400, "Invalid booking ID")
                return

            connection = sqlite3.connect("booking_new.db")
            cursor = connection.cursor()

            if user["role"] == "teacher":
                cursor.execute("""
                    DELETE FROM bookings
                    WHERE id = ?
                    AND datetime(date || ' ' || end) > datetime('now', 'localtime')
                """, (booking_id,))

            elif user["role"] == "student":
                cursor.execute("""
                    DELETE FROM bookings
                    WHERE id = ? AND user_id = ?
                    AND datetime(date || ' ' || end) > datetime('now', 'localtime')
                """, (booking_id, user["user_id"]))

            else:
                connection.close()
                self.send_error(403, "Access denied")
                return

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

        user = self.get_user()

        if user is None:
            self.send_error(401, "Unauthorized")
            return

        room = booking["room"][0]
        date = booking["date"][0]
        start = booking["start"][0]
        end = booking["end"][0]

        try:
            booking_start = datetime.strptime(f"{date} {start}", "%Y-%m-%d %H:%M")

            booking_end = datetime.strptime(f"{date} {end}", "%Y-%m-%d %H:%M")

        except ValueError:
            self.send_error(400, "Invalid date or time")
            return

        now = datetime.now()
        max_date = now.date() + timedelta(days=30)

        if booking_start < now:
            self.send_error(400, "Cannot book in the past")
            return

        if booking_start.date() > max_date:
            self.send_error(400, "Maximum booking period is 30 days")
            return

        if booking_end <= booking_start:
            self.send_error(400, "Invalid booking time")
            return

        computer = booking["computer"][0]

        connection = sqlite3.connect("booking_new.db")
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT computers.id
            FROM computers
            JOIN rooms ON computers.room_id = rooms.id
            WHERE rooms.name = ?
            AND computers.number = ?
        """,
            (room, computer),
        )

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

        cursor.execute(
            """
            SELECT id FROM bookings
            WHERE computer_id = ?
            AND date = ?
            AND start < ?
            AND end > ?
        """,
            (computer_id, date, end, start),
        )

        if cursor.fetchone() is not None:
            connection.close()

            self.send_response(409)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()

            self.wfile.write("Компьютер уже занят на выбранное время!".encode("utf-8"))
            return

        cursor.execute(
            """
            INSERT INTO bookings
            (computer_id, date, start, end, user_id)
            VALUES (?, ?, ?, ?, ?)
        """,
            (computer_id, date, start, end, user["user_id"]),
        )

        connection.commit()
        connection.close()

        print("Бронирование сохранено!")

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

        self.wfile.write("Место успешно забронировано!".encode("utf-8"))


server = HTTPServer(("localhost", 8000), Handler)

print("Сервер запущен: http://localhost:8000")

server.serve_forever()
