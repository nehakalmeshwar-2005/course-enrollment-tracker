# Course Enrollment Tracker

A Streamlit application for a college department to record and review elective-course enrollments.

## Problem Statement

The department needs a simple local application to:

- Record which student enrolled in which elective course
- Review all enrollment records
- Find total enrollment activity
- Identify the most enrolled course, including ties
- Compare enrollment counts across the fixed course list

The application stores its data locally in SQLite and uses pandas for table and chart data.

## Features

### Dashboard

- Total enrollments metric
- Most enrolled course metric, with all ties shown
- Number of courses with records
- Active student count for records with `Enrolled` status
- Course-wise bar chart
- Five most recent enrollments
- Friendly empty-state messages

### Add Enrollment

- Two-column form
- Student name input
- Fixed course dropdown
- Date picker
- Status selector
- Success toast
- Form reset after a successful save
- Blank-name and duplicate-entry validation

### Records

- Search by student name
- Filter by course, status, and date range
- Sort by newest, oldest, student name, course name, or status
- Sortable data table
- CSV download
- Friendly no-match message

### Analytics

- Course-wise count table and bar chart
- Status breakdown chart
- Daily enrollment timeline chart
- Friendly no-data message

## Tech Stack

- Python
- Streamlit
- SQLite
- pandas
- pytest
- Git

The application uses Streamlit's built-in charts and data table components.

## Folder Structure

```text
Course Enrollment Tracker/
├── .streamlit/
│   └── config.toml
├── tests/
│   └── test_database.py
├── .venv/
├── app.py
├── courses.db
├── database.py
├── requirements.txt
└── README.md
```

- `app.py` contains the Streamlit interface and page routing.
- `database.py` contains SQLite schema, validation, and database operations.
- `courses.db` is the local SQLite database created by the application.
- `.streamlit/config.toml` defines the light theme and server settings.
- `tests/test_database.py` contains pytest database tests using temporary databases.

## Database Schema

Database file: `courses.db`

Table: `enrollments`

| Column | Type | Constraints |
|---|---|---|
| `enrollment_id` | INTEGER | PRIMARY KEY, AUTOINCREMENT |
| `student_name` | TEXT | NOT NULL |
| `course_name` | TEXT | NOT NULL |
| `enroll_date` | TEXT | NOT NULL, `YYYY-MM-DD` |
| `status` | TEXT | NOT NULL, one of `Enrolled`, `Completed`, or `Dropped` |

The database also creates a unique index on normalized student and course names. Normalization uses lowercase text with leading/trailing spaces removed, so duplicate student/course pairs are rejected regardless of capitalization or extra spaces.

## Fixed Course List

- Artificial Intelligence
- Cloud Computing
- Cybersecurity
- Data Science
- Machine Learning
- Web Development

## Windows Setup

Open PowerShell or the VS Code terminal in the project folder.

### 1. Create a virtual environment

```powershell
python -m venv .venv
```

### 2. Activate it

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Run the application

```powershell
streamlit run app.py
```

Streamlit will open the application in the default browser. If it does not open automatically, use the local URL printed in the terminal.

The application creates `courses.db` automatically when it starts.

## Run Tests

From the activated virtual environment:

```powershell
python -m pytest tests/test_database.py -v
```

The tests use pytest's temporary-directory fixture. They create a temporary database file and do not modify `courses.db`.

## Screenshots

Add screenshots here after running the application.

### Dashboard

<!-- Placeholder: add dashboard screenshot -->

### Add Enrollment

<!-- Placeholder: add enrollment form screenshot -->

### Records

<!-- Placeholder: add records screenshot -->

### Analytics

<!-- Placeholder: add analytics screenshot -->

## Assumptions

- The application is used by one department on a local Windows computer.
- A student cannot have more than one enrollment record for the same course.
- Course names come from the fixed list in `database.py`.
- Enrollment dates are entered as real calendar dates and stored in `YYYY-MM-DD` format.
- The application is not intended to provide login or user accounts.
- Counts include every record, including records with `Dropped` status.
- Active students are distinct student names with `Enrolled` status.

## Limitations

- No login or authentication
- No edit or delete functionality
- No support for adding a new course to the dropdown
- SQLite is local to the computer running the application
- The application is not designed for simultaneous multi-user database writes
- CSV download contains the currently filtered records
- The application does not include a backup or restore feature

## Future Improvements

- Add edit and delete actions
- Add an administrator-managed course list
- Add a backup and restore feature
- Add automated UI tests
- Add deployment configuration for a hosted environment
- Add filtering for additional fields
