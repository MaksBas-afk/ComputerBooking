from http.server import SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from http.cookies import SimpleCookie
import json
import secrets


sessions = {}


class Handler(SimpleHTTPRequestHandler):

    auth_service = None
    booking_service = None
    def handle(self):
        try:
            super().handle()

        except (BrokenPipeError, ConnectionResetError):
            pass

    def get_user(self):
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))

        if "session" not in cookie:
            return None

        return sessions.get(cookie["session"].value)

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header(
            "Content-Type", "application/json; charset=utf-8"
        )
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def send_text(self, text, status=200):
        self.send_response(status)
        self.send_header(
            "Content-Type", "text/html; charset=utf-8"
        )
        self.end_headers()
        self.wfile.write(text.encode("utf-8"))

    def redirect(self, location, cookie=None):
        self.send_response(303)

        if cookie:
            self.send_header("Set-Cookie", cookie)

        self.send_header("Location", location)
        self.end_headers()

    def do_HEAD(self):
        self.send_error(405, "Method not allowed")

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        user = self.get_user()
        if path in (
            "/favicon.ico",
            "/apple-touch-icon.png",
            "/apple-touch-icon-precomposed.png"
        ):
            self.send_response(204)
            self.end_headers()
            return

        allowed_paths = (
            "/", "/index.html", "/login.html",
            "/register.html", "/admin.html",
            "/student.html", "/style.css",
            "/availability", "/bookings",
            "/my-bookings", "/me", "/logout"
        )

        if path not in allowed_paths:
            self.send_error(403, "Access denied")
            return

        protected_paths = (
            "/", "/index.html", "/availability",
            "/admin.html", "/bookings",
            "/student.html", "/my-bookings"
        )

        if path in protected_paths and user is None:
            self.redirect("/login.html")
            return

        if path in ("/admin.html", "/bookings"):
            if user["role"] != "teacher":
                self.send_error(403, "Access denied")
                return

        if path in ("/student.html", "/my-bookings"):
            if user["role"] != "student":
                self.send_error(403, "Access denied")
                return

        if path == "/availability":
            params = parse_qs(url.query)

            try:
                room = params["room"][0]
                date = params["date"][0]
                start = params["start"][0]
                end = params["end"][0]

            except (KeyError, IndexError):
                self.send_error(400, "Missing parameters")
                return

            if start >= end:
                self.send_error(400, "Invalid time")
                return

            occupied = self.booking_service.get_occupied(
                room, date, start, end
            )

            self.send_json(occupied)

        elif path == "/bookings":
            self.send_json(
                self.booking_service.get_all()
            )

        elif path == "/my-bookings":
            self.send_json(
                self.booking_service.get_by_user(
                    user["user_id"]
                )
            )

        elif path == "/me":
            if user is None:
                self.send_error(401, "Unauthorized")
                return

            self.send_json({
                "username": user["username"]
            })

        elif path == "/logout":
            cookie = SimpleCookie()
            cookie.load(self.headers.get("Cookie", ""))

            if "session" in cookie:
                sessions.pop(
                    cookie["session"].value, None
                )

            self.redirect(
                "/login.html",
                "session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
            )

        else:
            super().do_GET()
    def do_POST(self):
        path = urlparse(self.path).path

        if path not in (
            "/register", "/login", "/booking", "/cancel"
        ):
            self.send_error(404, "Not found")
            return

        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length).decode("utf-8")
        form = parse_qs(data)

        def get(name):
            return form.get(name, [""])[0]

        if path == "/register":

            result = self.auth_service.register(
                get("username"),
                get("password"),
                get("confirm_password")
            )

            errors = {
                "invalid_username": (400, "Invalid username"),
                "invalid_password": (400, "Invalid password length"),
                "passwords_mismatch": (400, "Passwords do not match"),
                "username_exists": (409, "Username already exists")
            }

            if result in errors:
                self.send_error(*errors[result])
                return

            self.redirect("/login.html")
            return

        if path == "/login":

            user = self.auth_service.login(
                get("username"),
                get("password")
            )

            if user is None:
                self.send_text(
                    '<h1>Неверный логин или пароль</h1>'
                    '<a href="/login.html">Попробовать снова</a>',
                    401
                )
                return

            token = secrets.token_hex(32)

            sessions[token] = {
                "user_id": user.id,
                "username": user.username,
                "role": user.role
            }

            if user.role == "teacher":
                location = "/admin.html"
            else:
                location = "/index.html"

            self.redirect(
                location,
                f"session={token}; Path=/; HttpOnly; SameSite=Lax"
            )

            return

        user = self.get_user()

        if user is None:
            self.send_error(401, "Unauthorized")
            return

        if path == "/cancel":

            try:
                booking_id = int(get("id"))

            except ValueError:
                self.send_error(400, "Invalid booking ID")
                return

            if user["role"] not in ("student", "teacher"):
                self.send_error(403, "Access denied")
                return

            deleted = self.booking_service.cancel(
                booking_id,
                user["user_id"],
                user["role"]
            )

            if not deleted:
                self.send_error(404, "Booking not found")
                return

            self.send_json({"success": True})
            return

        if path == "/booking":

            result = self.booking_service.create(
                get("room"),
                get("computer"),
                get("date"),
                get("start"),
                get("end"),
                user["user_id"]
            )

            errors = {
                "invalid_datetime": "Invalid date or time",
                "past_date": "Cannot book in the past",
                "too_far": "Maximum booking period is 30 days",
                "invalid_time": "Invalid booking time",
                "not_found": "Computer not found"
            }

            if result in errors:
                self.send_error(400, errors[result])
                return

            if result == "occupied":
                self.send_text(
                    "Компьютер уже занят на выбранное время!",
                    409
                )
                return

            if result == "success":
                self.send_text(
                    "Место успешно забронировано!"
                )
                return

            self.send_error(500, "Internal server error")