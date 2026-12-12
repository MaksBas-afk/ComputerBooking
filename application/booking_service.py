from datetime import datetime, timedelta
from domain.repositories import BookingRepository


class BookingService:

    def __init__(self, repository: BookingRepository):
        self.repository = repository

    def get_all(self):
        return self.repository.get_all()

    def get_by_user(self, user_id):
        return self.repository.get_by_user(user_id)

    def get_occupied(self, room, date, start, end):
        return self.repository.get_occupied(
            room, date, start, end
        )

    def create(self, room, computer, date, start, end, user_id):

        try:
            booking_start = datetime.strptime(
                f"{date} {start}", "%Y-%m-%d %H:%M"
            )

            booking_end = datetime.strptime(
                f"{date} {end}", "%Y-%m-%d %H:%M"
            )

        except ValueError:
            return "invalid_datetime"

        now = datetime.now()
        max_date = now.date() + timedelta(days=30)

        if booking_start < now:
            return "past_date"

        if booking_start.date() > max_date:
            return "too_far"

        if booking_end <= booking_start:
            return "invalid_time"

        return self.repository.create(
            room, computer, date,
            start, end, user_id
        )

    def cancel(self, booking_id, user_id, role):
        return self.repository.cancel(
            booking_id, user_id, role
        )