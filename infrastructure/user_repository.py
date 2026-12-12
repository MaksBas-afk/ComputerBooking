from infrastructure.database import get_connection
from domain.entities import User


class SQLiteUserRepository:

    def find_by_username(self, username):
        connection = get_connection()

        try:
            row = connection.execute("""
                SELECT id, username, password_hash, role
                FROM users
                WHERE username = ?
            """, (username,)).fetchone()

            if row is None:
                return None

            return User(**dict(row))

        finally:
            connection.close()

    def create(self, username, password_hash, role):
        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO users
                (username, password_hash, role)
                VALUES (?, ?, ?)
            """, (username, password_hash, role))

            connection.commit()

        finally:
            connection.close()