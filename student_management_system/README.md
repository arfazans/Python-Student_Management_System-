# Student Management System

A desktop mini project built with Python, Tkinter and SQLite. It is designed for
Python 3.14 and uses only Python's standard library.

## Features

- Add student records with roll number, name, email, phone, course and semester.
- View all records in a table and search across student details.
- Select a record to edit it, or delete it after confirmation.
- Export all records to a CSV file.
- Keep the Tkinter interface responsive while CSV export runs in a background
  thread.
- Create the SQLite database and `students` table automatically on first run.

Roll numbers must be unique. All form fields are required; email and phone
formats are checked before saving.

## Run

Open PowerShell in this folder and run:

```powershell
& 'C:\Python314\python.exe' main.py
```

The database file, `students.db`, is created in this folder the first time the
application starts. No MySQL server, package installation or internet
connection is required.

## Run the tests

```powershell
& 'C:\Python314\python.exe' -m unittest -v test_database
```

The tests use temporary databases and do not modify the application's
`students.db` file.

## Database design

The `students` table has these columns:

| Column | Description |
| --- | --- |
| `student_id` | Auto-incrementing primary key |
| `roll_number` | Required unique student roll number |
| `full_name` | Student name |
| `email` | Email address |
| `phone` | Contact number |
| `course` | Course name |
| `semester` | Semester or year |
| `created_at` | Record creation time |

SQLite is used to keep the mini project self-contained. It demonstrates
relational database connectivity without requiring a separately configured
server. XAMPP/MySQL can be considered as a later extension if required by the
subject teacher.

## Python syllabus concepts demonstrated

- **Fundamentals and control flow:** input validation, conditions, loops and
  exception handling.
- **Functions:** separate operations for saving, searching, updating,
  deleting, refreshing and exporting records.
- **OOP:** `Student`, `StudentDatabase` and `StudentManagementApp` organize
  data and application behavior.
- **Data structures:** dictionaries hold form variables, lists hold query
  results, and tuples carry background-export results.
- **File handling:** CSV records are written with UTF-8 encoding.
- **GUI:** Tkinter and ttk provide the data-entry form, search bar, table and
  action buttons.
- **Database connectivity:** SQLite parameterized queries implement create,
  read, update and delete operations.
- **Multithreading:** CSV file writing runs in a worker thread. The worker
  communicates its result through a queue, and Tkinter displays it on the main
  thread.
