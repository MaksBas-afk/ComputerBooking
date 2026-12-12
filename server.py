from http.server import HTTPServer

from infrastructure.user_repository import SQLiteUserRepository
from infrastructure.booking_repository import SQLiteBookingRepository
from infrastructure.password_hasher import hash_password, verify_password

from application.auth_service import AuthService
from application.booking_service import BookingService

from presentation.handlers import Handler


def main():
    user_repository = SQLiteUserRepository()
    booking_repository = SQLiteBookingRepository()

    auth_service = AuthService(
        user_repository,
        hash_password,
        verify_password
    )

    booking_service = BookingService(
        booking_repository
    )

    Handler.auth_service = auth_service
    Handler.booking_service = booking_service

    server = HTTPServer(("localhost", 8000), Handler)

    print("Сервер запущен: http://localhost:8000")

    server.serve_forever()


if __name__ == "__main__":
    main()