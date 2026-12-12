from typing import Protocol
from domain.entities import User


class UserRepository(Protocol):

    def find_by_username(self, username: str) -> User | None:
        ...

    def create(self, username, password_hash, role):
        ...


class BookingRepository(Protocol):

    def get_all(self):
        ...

    def get_by_user(self, user_id):
        ...

    def get_occupied(self, room, date, start, end):
        ...

    def create(self, room, computer, date, start, end, user_id):
        ...

    def cancel(self, booking_id, user_id, role):
        ...