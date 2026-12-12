from infrastructure.database import get_connection


class SQLiteBookingRepository:

    def get_all(self):
        connection = get_connection()

        try:
            rows = connection.execute("""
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
            """).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()

    def get_occupied(self, room, date, start, end):
        connection = get_connection()

        try:
            rows = connection.execute("""
                SELECT DISTINCT computers.number
                FROM bookings
                JOIN computers ON bookings.computer_id = computers.id
                JOIN rooms ON computers.room_id = rooms.id
                WHERE rooms.name = ?
                AND bookings.date = ?
                AND bookings.start < ?
                AND bookings.end > ?
            """, (room, date, end, start)).fetchall()

            return [row["number"] for row in rows]

        finally:
            connection.close()

    def get_by_user(self, user_id):
        connection = get_connection()

        try:
            rows = connection.execute("""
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
            """, (user_id,)).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()

    def create(self, room, computer, date, start, end, user_id):
        connection = get_connection()

        try:
            connection.execute("BEGIN IMMEDIATE")

            row = connection.execute("""
                SELECT computers.id
                FROM computers
                JOIN rooms ON computers.room_id = rooms.id
                WHERE rooms.name = ?
                AND computers.number = ?
            """, (room, computer)).fetchone()

            if row is None:
                return "not_found"

            computer_id = row["id"]

            occupied = connection.execute("""
                SELECT id FROM bookings
                WHERE computer_id = ?
                AND date = ?
                AND start < ?
                AND end > ?
            """, (computer_id, date, end, start)).fetchone()

            if occupied:
                return "occupied"

            connection.execute("""
                INSERT INTO bookings
                (computer_id, date, start, end, user_id)
                VALUES (?, ?, ?, ?, ?)
            """, (computer_id, date, start, end, user_id))

            connection.commit()

            return "success"

        finally:
            connection.close()

    def cancel(self, booking_id, user_id, role):
        connection = get_connection()

        try:
            if role == "teacher":
                cursor = connection.execute("""
                    DELETE FROM bookings
                    WHERE id = ?
                    AND datetime(date || ' ' || end)
                    > datetime('now', 'localtime')
                """, (booking_id,))

            elif role == "student":
                cursor = connection.execute("""
                    DELETE FROM bookings
                    WHERE id = ?
                    AND user_id = ?
                    AND datetime(date || ' ' || end)
                    > datetime('now', 'localtime')
                """, (booking_id, user_id))

            else:
                return False

            connection.commit()

            return cursor.rowcount > 0

        finally:
            connection.close()