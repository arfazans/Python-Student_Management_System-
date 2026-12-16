import csv
from pathlib import Path
from typing import Iterable

from database import Student


def export_students_to_csv(
    students: Iterable[Student], destination: str | Path
) -> None:
    columns = (
        "student_id",
        "roll_number",
        "full_name",
        "email",
        "phone",
        "course",
        "semester",
    )
    with Path(destination).open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=columns)
        writer.writeheader()
        for student in students:
            writer.writerow(
                {
                    "student_id": student.student_id,
                    "roll_number": student.roll_number,
                    "full_name": student.full_name,
                    "email": student.email,
                    "phone": student.phone,
                    "course": student.course,
                    "semester": student.semester,
                }
            )
