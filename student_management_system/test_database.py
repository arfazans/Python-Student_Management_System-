import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import Student, StudentDatabase
from export_utils import export_students_to_csv


class StudentDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "test_students.db"
        self.database = StudentDatabase(database_path)
        self.database.initialize()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    @staticmethod
    def sample_student(
        roll_number: str = "MCA001", full_name: str = "Asha Patil"
    ) -> Student:
        return Student(
            roll_number=roll_number,
            full_name=full_name,
            email="asha@example.com",
            phone="9876543210",
            course="MCA",
            semester="1",
        )

    def test_add_list_search_update_and_delete_student(self) -> None:
        student_id = self.database.add_student(self.sample_student())

        records = self.database.list_students()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].student_id, student_id)
        self.assertEqual(self.database.list_students("asha")[0].roll_number, "MCA001")
        self.assertEqual(self.database.list_students("not found"), [])

        updated = self.sample_student(full_name="Asha Shah")
        self.database.update_student(student_id, updated)
        self.assertEqual(self.database.list_students()[0].full_name, "Asha Shah")

        self.database.delete_student(student_id)
        self.assertEqual(self.database.list_students(), [])

    def test_roll_number_must_be_unique(self) -> None:
        self.database.add_student(self.sample_student())
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.add_student(
                self.sample_student(full_name="Different Student")
            )

    def test_export_writes_csv_header_and_student_data(self) -> None:
        self.database.add_student(self.sample_student())
        destination = Path(self.temporary_directory.name) / "students.csv"

        export_students_to_csv(self.database.list_students(), destination)

        with destination.open(encoding="utf-8-sig", newline="") as csv_file:
            rows = list(csv.DictReader(csv_file))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["roll_number"], "MCA001")
        self.assertEqual(rows[0]["full_name"], "Asha Patil")


if __name__ == "__main__":
    unittest.main()
