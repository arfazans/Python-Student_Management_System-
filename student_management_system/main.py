from __future__ import annotations

import queue
import re
import sqlite3
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from database import Student, StudentDatabase
from export_utils import export_students_to_csv


class StudentManagementApp:
    def __init__(self, root: tk.Tk, database: StudentDatabase) -> None:
        self.root = root
        self.database = database
        self.selected_student_id: int | None = None
        self.export_results: queue.Queue[tuple[bool, str]] = queue.Queue()
        self.form_values = {
            "roll_number": tk.StringVar(),
            "full_name": tk.StringVar(),
            "email": tk.StringVar(),
            "phone": tk.StringVar(),
            "course": tk.StringVar(),
            "semester": tk.StringVar(),
        }
        self.search_value = tk.StringVar()

        self.root.title("Student Management System")
        self.root.geometry("1120x700")
        self.root.minsize(900, 600)
        self.root.configure(bg="#f3f6fb")
        self._configure_style()
        self._build_layout()
        self.refresh_students()

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 9))
        style.configure(
            "Treeview.Heading", font=("Segoe UI", 9, "bold"), padding=(6, 8)
        )
        style.configure("TButton", padding=(10, 7))
        style.configure("Accent.TButton", font=("Segoe UI", 9, "bold"))

    def _build_layout(self) -> None:
        header = tk.Frame(self.root, bg="#17365d", padx=24, pady=18)
        header.pack(fill="x")
        tk.Label(
            header,
            text="Student Management System",
            font=("Segoe UI", 20, "bold"),
            fg="white",
            bg="#17365d",
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Add, update, find and maintain student records",
            font=("Segoe UI", 10),
            fg="#d9e7f7",
            bg="#17365d",
        ).pack(anchor="w", pady=(3, 0))

        content = ttk.Frame(self.root, padding=16)
        content.pack(fill="both", expand=True)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        self._build_form(content)
        self._build_records(content)

        self.status_label = ttk.Label(
            self.root, text="Ready", anchor="w", padding=(16, 7)
        )
        self.status_label.pack(fill="x")

    def _build_form(self, parent: ttk.Frame) -> None:
        form = ttk.LabelFrame(parent, text="Student Details", padding=14)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        form.columnconfigure(0, weight=1)

        fields = (
            ("Roll Number *", "roll_number"),
            ("Full Name *", "full_name"),
            ("Email *", "email"),
            ("Phone *", "phone"),
            ("Course *", "course"),
            ("Semester *", "semester"),
        )
        for row, (label, key) in enumerate(fields):
            ttk.Label(form, text=label).grid(
                row=row * 2, column=0, sticky="w", pady=(7, 3)
            )
            ttk.Entry(form, textvariable=self.form_values[key], width=31).grid(
                row=row * 2 + 1, column=0, sticky="ew"
            )

        ttk.Button(
            form,
            text="Add Student",
            style="Accent.TButton",
            command=self.add_student,
        ).grid(row=12, column=0, sticky="ew", pady=(18, 5))
        ttk.Button(form, text="Update Selected", command=self.update_student).grid(
            row=13, column=0, sticky="ew", pady=5
        )
        ttk.Button(form, text="Clear Form", command=self.clear_form).grid(
            row=14, column=0, sticky="ew", pady=5
        )

    def _build_records(self, parent: ttk.Frame) -> None:
        records = ttk.LabelFrame(parent, text="Student Records", padding=12)
        records.grid(row=0, column=1, sticky="nsew")
        records.columnconfigure(0, weight=1)
        records.rowconfigure(1, weight=1)

        search_bar = ttk.Frame(records)
        search_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        search_bar.columnconfigure(0, weight=1)
        search_entry = ttk.Entry(search_bar, textvariable=self.search_value)
        search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 7))
        search_entry.bind("<Return>", lambda _event: self.search_students())
        ttk.Button(
            search_bar, text="Search", command=self.search_students
        ).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(
            search_bar, text="Show All", command=self.show_all_students
        ).grid(row=0, column=2)

        columns = (
            "student_id",
            "roll_number",
            "full_name",
            "email",
            "phone",
            "course",
            "semester",
        )
        self.student_table = ttk.Treeview(
            records, columns=columns, show="headings", selectmode="browse"
        )
        headings = {
            "student_id": ("ID", 45),
            "roll_number": ("Roll Number", 100),
            "full_name": ("Name", 145),
            "email": ("Email", 170),
            "phone": ("Phone", 105),
            "course": ("Course", 105),
            "semester": ("Semester", 80),
        }
        for key, (title, width) in headings.items():
            self.student_table.heading(key, text=title)
            self.student_table.column(key, width=width, minwidth=45, anchor="w")
        self.student_table.grid(row=1, column=0, sticky="nsew")
        self.student_table.bind("<<TreeviewSelect>>", self.load_selected_student)

        scrollbar = ttk.Scrollbar(
            records, orient="vertical", command=self.student_table.yview
        )
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.student_table.configure(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(records)
        actions.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self.delete_button = ttk.Button(
            actions,
            text="Delete Selected",
            command=self.delete_student,
        )
        self.delete_button.pack(side="left")
        self.export_button = ttk.Button(
            actions,
            text="Export All to CSV",
            command=self.export_students,
        )
        self.export_button.pack(side="right")

    def _student_from_form(self) -> Student | None:
        values = {
            key: variable.get().strip()
            for key, variable in self.form_values.items()
        }
        if not all(values.values()):
            messagebox.showwarning(
                "Missing information",
                "Please complete all fields marked with an asterisk.",
                parent=self.root,
            )
            return None

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", values["email"]):
            messagebox.showwarning(
                "Invalid email", "Enter a valid email address.", parent=self.root
            )
            return None

        phone_digits = re.sub(r"\D", "", values["phone"])
        if len(phone_digits) < 7 or not re.fullmatch(
            r"\+?[\d\s()-]+", values["phone"]
        ):
            messagebox.showwarning(
                "Invalid phone",
                "Enter a phone number with at least 7 digits.",
                parent=self.root,
            )
            return None

        return Student(**values)

    def add_student(self) -> None:
        student = self._student_from_form()
        if student is None:
            return
        try:
            self.database.add_student(student)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Duplicate roll number",
                "A student with this roll number already exists.",
                parent=self.root,
            )
            return
        except sqlite3.Error as error:
            messagebox.showerror(
                "Database error", str(error), parent=self.root
            )
            return
        self.clear_form()
        self.status_label.configure(text="Student added successfully.")

    def update_student(self) -> None:
        if self.selected_student_id is None:
            messagebox.showinfo(
                "Select a student",
                "Select a record from the table before updating it.",
                parent=self.root,
            )
            return
        student = self._student_from_form()
        if student is None:
            return
        try:
            self.database.update_student(self.selected_student_id, student)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Duplicate roll number",
                "Another student already uses this roll number.",
                parent=self.root,
            )
            return
        except (sqlite3.Error, LookupError) as error:
            messagebox.showerror(
                "Unable to update student", str(error), parent=self.root
            )
            self.refresh_students()
            return
        self.clear_form()
        self.status_label.configure(text="Student updated successfully.")

    def delete_student(self) -> None:
        selection = self.student_table.selection()
        if not selection:
            messagebox.showinfo(
                "Select a student",
                "Select a record from the table before deleting it.",
                parent=self.root,
            )
            return
        if not messagebox.askyesno(
            "Confirm deletion",
            "Delete the selected student record?",
            parent=self.root,
        ):
            return
        student_id = int(self.student_table.item(selection[0], "values")[0])
        try:
            self.database.delete_student(student_id)
        except (sqlite3.Error, LookupError) as error:
            messagebox.showerror(
                "Unable to delete student", str(error), parent=self.root
            )
            self.refresh_students()
            return
        self.clear_form()
        self.status_label.configure(text="Student deleted successfully.")

    def load_selected_student(self, _event: tk.Event) -> None:
        selection = self.student_table.selection()
        if not selection:
            return
        values = self.student_table.item(selection[0], "values")
        self.selected_student_id = int(values[0])
        for key, value in zip(self.form_values, values[1:]):
            self.form_values[key].set(value)

    def refresh_students(self, search_text: str = "") -> None:
        try:
            students = self.database.list_students(search_text)
        except sqlite3.Error as error:
            messagebox.showerror(
                "Database error", str(error), parent=self.root
            )
            return
        for item in self.student_table.get_children():
            self.student_table.delete(item)
        for student in students:
            self.student_table.insert(
                "",
                "end",
                values=(
                    student.student_id,
                    student.roll_number,
                    student.full_name,
                    student.email,
                    student.phone,
                    student.course,
                    student.semester,
                ),
            )
        self.status_label.configure(
            text=f"Showing {len(students)} student record(s)."
        )

    def search_students(self) -> None:
        self.refresh_students(self.search_value.get())

    def show_all_students(self) -> None:
        self.search_value.set("")
        self.refresh_students()

    def clear_form(self) -> None:
        self.selected_student_id = None
        for variable in self.form_values.values():
            variable.set("")
        for selected in self.student_table.selection():
            self.student_table.selection_remove(selected)
        self.refresh_students(self.search_value.get())

    def export_students(self) -> None:
        destination = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export student records",
            defaultextension=".csv",
            filetypes=(("CSV files", "*.csv"),),
            initialfile="student_records.csv",
        )
        if not destination:
            return
        try:
            students = self.database.list_students()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Database error", str(error), parent=self.root
            )
            return

        self.export_button.configure(state="disabled")
        self.status_label.configure(text="Exporting records in the background...")
        worker = threading.Thread(
            target=self._export_worker,
            args=(students, Path(destination)),
            daemon=True,
        )
        worker.start()
        self.root.after(100, self._process_export_result)

    def _export_worker(self, students: list[Student], destination: Path) -> None:
        try:
            export_students_to_csv(students, destination)
        except Exception as error:
            self.export_results.put((False, str(error)))
        else:
            self.export_results.put((True, str(destination)))

    def _process_export_result(self) -> None:
        try:
            succeeded, result = self.export_results.get_nowait()
        except queue.Empty:
            self.root.after(100, self._process_export_result)
            return

        self.export_button.configure(state="normal")
        if succeeded:
            self.status_label.configure(text=f"CSV exported to {result}")
            messagebox.showinfo(
                "Export complete",
                f"Student records were exported to:\n{result}",
                parent=self.root,
            )
        else:
            self.status_label.configure(text="CSV export failed.")
            messagebox.showerror(
                "Export failed", result, parent=self.root
            )


def main() -> None:
    root = tk.Tk()
    database = StudentDatabase()
    try:
        database.initialize()
    except sqlite3.Error as error:
        messagebox.showerror(
            "Database error",
            f"Could not initialize the student database:\n{error}",
            parent=root,
        )
        root.destroy()
        return
    StudentManagementApp(root, database)
    root.mainloop()


if __name__ == "__main__":
    main()
