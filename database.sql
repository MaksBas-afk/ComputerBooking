
PRAGMA foreign_keys = ON;

CREATE TABLE rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE computers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER NOT NULL,
    number INTEGER NOT NULL,
    FOREIGN KEY (room_id) REFERENCES rooms(id),
    UNIQUE (room_id, number)
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    computer_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    FOREIGN KEY (computer_id) REFERENCES computers(id),
    CHECK (start < end)
);

INSERT INTO rooms (name)
VALUES ('301'), ('302'), ('303');

INSERT INTO computers (room_id, number)
VALUES
    (1, 1), (1, 2), (1, 3),
    (1, 4), (1, 5), (1, 6),
    (1, 7), (1, 8), (1, 9),
    (1, 10), (1, 11), (1, 12),
    (1, 13), (1, 14), (1, 15),

    (2, 1), (2, 2), (2, 3),
    (2, 4), (2, 5), (2, 6),
    (2, 7), (2, 8), (2, 9),
    (2, 10), (2, 11), (2, 12),
    (2, 13), (2, 14), (2, 15),

    (3, 1), (3, 2), (3, 3),
    (3, 4), (3, 5), (3, 6),
    (3, 7), (3, 8), (3, 9),
    (3, 10), (3, 11), (3, 12),
    (3, 13), (3, 14), (3, 15);

INSERT INTO bookings (computer_id, date, start, end)
VALUES
    (1, '2026-12-08', '09:00', '10:30'),
    (16, '2026-12-08', '11:00', '12:30'),
    (31, '2026-12-09', '10:00', '11:30');

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (
        role IN ('student', 'teacher')
    )
);