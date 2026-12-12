from dataclasses import dataclass


@dataclass
class User:
    id: int
    username: str
    password_hash: str
    role: str


@dataclass
class Booking:
    id: int
    computer_id: int
    date: str
    start: str
    end: str
    user_id: int | None


@dataclass
class Room:
    id: int
    name: str


@dataclass
class Computer:
    id: int
    room_id: int
    number: int