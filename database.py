"""SQLite database operations for the Course Enrollment Tracker."""

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import sqlite3


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "courses.db"

COURSES = (
    "Artificial Intelligence",
    "Cloud Computing",
    "Cybersecurity",
    "Data Science",
    "Machine Learning",
    "Web Development",
)
STATUSES = ("Enrolled", "Completed", "Dropped")


class DuplicateEnrollmentError(ValueError):
    """Raised when a student is already enrolled in the same course."""


@contextmanager
def _connect(db_path):
    """Open a SQLite connection, commit, and close it safely."""
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _clean_name(value):
    """Trim names and collapse repeated spaces."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())


def _validate_date(value):
    """Accept only real calendar dates in YYYY-MM-DD format."""
    if not isinstance(value, str):
        raise ValueError("Enroll date must be a valid YYYY-MM-DD date.")
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Enroll date must be a valid YYYY-MM-DD date.") from exc
    if parsed.strftime("%Y-%m-%d") != value:
        raise ValueError("Enroll date must be a valid YYYY-MM-DD date.")


def initialize_database(db_path=DEFAULT_DB_PATH):
    """Create the database table and duplicate-prevention index."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with _connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS enrollments (
                enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                course_name TEXT NOT NULL,
                enroll_date TEXT NOT NULL,
                status TEXT NOT NULL
                    CHECK (status IN ('Enrolled', 'Completed', 'Dropped'))
            )
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_student_course
            ON enrollments (
                lower(trim(student_name)),
                lower(trim(course_name))
            )
            """
        )


def add_enrollment(
    student_name,
    course_name,
    enroll_date,
    status,
    db_path=DEFAULT_DB_PATH,
):
    """Validate and insert one enrollment."""
    clean_student = _clean_name(student_name)
    clean_course = _clean_name(course_name)

    if not clean_student:
        raise ValueError("Student name cannot be blank.")
    if course_name not in COURSES:
        raise ValueError("Choose a course from the fixed course list.")
    if status not in STATUSES:
        raise ValueError("Choose a valid enrollment status.")
    _validate_date(enroll_date)

    initialize_database(db_path)
    try:
        with _connect(db_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO enrollments
                    (student_name, course_name, enroll_date, status)
                VALUES (?, ?, ?, ?)
                """,
                (clean_student, clean_course, enroll_date, status),
            )
            return cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        raise DuplicateEnrollmentError(
            "This student is already enrolled in the selected course."
        ) from exc


def get_enrollments(
    search="",
    course="",
    status="",
    start_date="",
    end_date="",
    sort_column="enrollment_id",
    sort_direction="DESC",
    db_path=DEFAULT_DB_PATH,
):
    """Return filtered and sorted enrollment records."""
    initialize_database(db_path)

    allowed_columns = {
        "enrollment_id": "enrollment_id",
        "student_name": "student_name",
        "course_name": "course_name",
        "enroll_date": "enroll_date",
        "status": "status",
    }
    if sort_column not in allowed_columns:
        raise ValueError("Unsupported sort column.")
    if sort_direction.upper() not in ("ASC", "DESC"):
        raise ValueError("Sort direction must be ASC or DESC.")

    clauses = []
    parameters = []
    if search:
        clauses.append("instr(lower(student_name), lower(?)) > 0")
        parameters.append(search.strip())
    if course:
        clauses.append("course_name = ?")
        parameters.append(course)
    if status:
        clauses.append("status = ?")
        parameters.append(status)
    if start_date:
        _validate_date(start_date)
        clauses.append("enroll_date >= ?")
        parameters.append(start_date)
    if end_date:
        _validate_date(end_date)
        clauses.append("enroll_date <= ?")
        parameters.append(end_date)

    where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    order_sql = (
        f" ORDER BY {allowed_columns[sort_column]} "
        f"{sort_direction.upper()} "
        "NULLS LAST"
    )
    sql = "SELECT * FROM enrollments" + where_sql + order_sql

    with _connect(db_path) as connection:
        rows = connection.execute(sql, parameters).fetchall()
    return [dict(row) for row in rows]


def get_total_enrollments(db_path=DEFAULT_DB_PATH):
    """Count every enrollment, including Dropped records."""
    initialize_database(db_path)
    with _connect(db_path) as connection:
        result = connection.execute(
            "SELECT COUNT(*) AS total FROM enrollments"
        ).fetchone()
    return result["total"]


def get_course_counts(db_path=DEFAULT_DB_PATH):
    """Return counts for every fixed course, including zero counts."""
    initialize_database(db_path)
    placeholders = ", ".join(["(?)"] * len(COURSES))
    sql = f"""
        WITH course_options(course_name) AS (VALUES {placeholders})
        SELECT
            course_options.course_name,
            COUNT(enrollments.enrollment_id) AS enrollment_count
        FROM course_options
        LEFT JOIN enrollments
            ON enrollments.course_name = course_options.course_name
        GROUP BY course_options.course_name
        ORDER BY enrollment_count DESC, course_options.course_name ASC
    """
    with _connect(db_path) as connection:
        rows = connection.execute(sql, COURSES).fetchall()
    return [dict(row) for row in rows]


def get_most_enrolled_courses(db_path=DEFAULT_DB_PATH):
    """Return every course tied for the highest enrollment count."""
    counts = get_course_counts(db_path)
    if not counts or counts[0]["enrollment_count"] == 0:
        return []
    highest = counts[0]["enrollment_count"]
    return [
        row for row in counts if row["enrollment_count"] == highest
    ]


def get_dashboard_summary(db_path=DEFAULT_DB_PATH):
    """Return metrics used by the dashboard."""
    initialize_database(db_path)
    with _connect(db_path) as connection:
        result = connection.execute(
            """
            SELECT
                COUNT(*) AS total_enrollments,
                COUNT(DISTINCT course_name) AS course_count,
                COUNT(DISTINCT
                    CASE
                        WHEN status = 'Enrolled'
                        THEN lower(trim(student_name))
                    END
                ) AS active_students
            FROM enrollments
            """
        ).fetchone()
    return dict(result)


def get_status_counts(db_path=DEFAULT_DB_PATH):
    """Return enrollment counts for each status."""
    initialize_database(db_path)
    with _connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT status, COUNT(*) AS enrollment_count
            FROM enrollments
            GROUP BY status
            ORDER BY status
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_enrollment_timeline(db_path=DEFAULT_DB_PATH):
    """Return daily enrollment counts in date order."""
    initialize_database(db_path)
    with _connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT enroll_date, COUNT(*) AS enrollment_count
            FROM enrollments
            GROUP BY enroll_date
            ORDER BY enroll_date ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_recent_enrollments(limit=5, db_path=DEFAULT_DB_PATH):
    """Return the newest enrollment records."""
    initialize_database(db_path)
    with _connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM enrollments
            ORDER BY enrollment_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
