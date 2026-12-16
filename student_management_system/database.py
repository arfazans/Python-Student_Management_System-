from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Student:
    roll_number: str
    full_name: str
    email: str
    phone: str
    course: str
    semester: str
    student_id: int | None = None


class StudentDatabase:
    def __init__(self, database_path: str | Path | None = None) -> None:
        self.database_path = Path(database_path) if database_path else (
            Path(__file__).resolve().parent / "students.db"
        )

    def _connection(self) -> closing[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return closing(connection)

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    roll_number TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    course TEXT NOT NULL,
                    semester TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.commit()

    @staticmethod
    def _student_from_row(row: sqlite3.Row) -> Student:
        return Student(
            student_id=row["student_id"],
            roll_number=row["roll_number"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            course=row["course"],
            semester=row["semester"],
        )

    def add_student(self, student: Student) -> int:
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO students
                    (roll_number, full_name, email, phone, course, semester)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    student.roll_number,
                    student.full_name,
                    student.email,
                    student.phone,
                    student.course,
                    student.semester,
                ),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def update_student(self, student_id: int, student: Student) -> None:
        with self._connection() as connection:
            cursor = connection.execute(
                """
                UPDATE students
                SET roll_number = ?, full_name = ?, email = ?, phone = ?,
                    course = ?, semester = ?
                WHERE student_id = ?
                """,
                (
                    student.roll_number,
                    student.full_name,
                    student.email,
                    student.phone,
                    student.course,
                    student.semester,
                    student_id,
                ),
            )
            connection.commit()
            if cursor.rowcount == 0:
                raise LookupError("The selected student no longer exists.")

    def delete_student(self, student_id: int) -> None:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM students WHERE student_id = ?", (student_id,)
            )
            connection.commit()
            if cursor.rowcount == 0:
                raise LookupError("The selected student no longer exists.")

    def list_students(self, search_text: str = "") -> list[Student]:
        search_text = search_text.strip()
        with self._connection() as connection:
            if search_text:
                pattern = f"%{search_text}%"
                rows = connection.execute(
                    """
                    SELECT student_id, roll_number, full_name, email, phone,
                           course, semester
                    FROM students
                    WHERE roll_number LIKE ? OR full_name LIKE ?
                       OR email LIKE ? OR phone LIKE ? OR course LIKE ?
                       OR semester LIKE ?
                    ORDER BY full_name COLLATE NOCASE, roll_number
                    """,
                    (pattern, pattern, pattern, pattern, pattern, pattern),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT student_id, roll_number, full_name, email, phone,
                           course, semester
                    FROM students
                    ORDER BY full_name COLLATE NOCASE, roll_number
                    """
                ).fetchall()
        return [self._student_from_row(row) for row in rows]
