"""Database tests that use a temporary SQLite file."""

import pytest

import database


@pytest.fixture
def db_path(tmp_path):
    """Return a fresh temporary database path for each test."""
    return tmp_path / "test_courses.db"


def test_add_record(db_path):
    enrollment_id = database.add_enrollment(
        "Ada Lovelace",
        "Data Science",
        "2026-12-25",
        "Enrolled",
        db_path=db_path,
    )

    records = database.get_enrollments(db_path=db_path)

    assert enrollment_id == 1
    assert records == [
        {
            "enrollment_id": 1,
            "student_name": "Ada Lovelace",
            "course_name": "Data Science",
            "enroll_date": "2026-12-25",
            "status": "Enrolled",
        }
    ]


@pytest.mark.parametrize("blank_name", ["", "   ", "\t\n"])
def test_blank_names_are_rejected(db_path, blank_name):
    with pytest.raises(ValueError, match="Student name cannot be blank"):
        database.add_enrollment(
            blank_name,
            "Data Science",
            "2026-12-25",
            "Enrolled",
            db_path=db_path,
        )


def test_duplicate_ignores_case_and_extra_spaces(db_path):
    database.add_enrollment(
        "Ada Lovelace",
        "Data Science",
        "2026-12-25",
        "Enrolled",
        db_path=db_path,
    )

    with pytest.raises(
        database.DuplicateEnrollmentError,
        match="already enrolled",
    ):
        database.add_enrollment(
            "  aDa   loveLace ",
            "Data Science",
            "2026-12-26",
            "Completed",
            db_path=db_path,
        )

    assert database.get_total_enrollments(db_path=db_path) == 1


def test_total_count_includes_dropped_records(db_path):
    database.add_enrollment(
        "Ada Lovelace",
        "Data Science",
        "2026-12-25",
        "Enrolled",
        db_path=db_path,
    )
    database.add_enrollment(
        "Grace Hopper",
        "Cybersecurity",
        "2026-12-25",
        "Dropped",
        db_path=db_path,
    )

    assert database.get_total_enrollments(db_path=db_path) == 2


def test_most_enrolled_course_returns_all_ties(db_path):
    records = [
        ("Ada Lovelace", "Data Science"),
        ("Grace Hopper", "Data Science"),
        ("Alan Turing", "Machine Learning"),
        ("Katherine Johnson", "Machine Learning"),
    ]
    for student_name, course_name in records:
        database.add_enrollment(
            student_name,
            course_name,
            "2026-12-25",
            "Enrolled",
            db_path=db_path,
        )

    top_courses = database.get_most_enrolled_courses(db_path=db_path)

    assert top_courses == [
        {
            "course_name": "Data Science",
            "enrollment_count": 2,
        },
        {
            "course_name": "Machine Learning",
            "enrollment_count": 2,
        },
    ]


def test_course_wise_count_includes_zero_courses(db_path):
    database.add_enrollment(
        "Ada Lovelace",
        "Data Science",
        "2026-12-25",
        "Enrolled",
        db_path=db_path,
    )

    counts = database.get_course_counts(db_path=db_path)
    count_by_course = {
        row["course_name"]: row["enrollment_count"] for row in counts
    }

    assert len(counts) == len(database.COURSES)
    assert count_by_course["Data Science"] == 1
    assert count_by_course["Machine Learning"] == 0


def test_empty_database_returns_empty_results(db_path):
    database.initialize_database(db_path=db_path)

    assert database.get_enrollments(db_path=db_path) == []
    assert database.get_total_enrollments(db_path=db_path) == 0
    assert database.get_most_enrolled_courses(db_path=db_path) == []
    assert all(
        row["enrollment_count"] == 0
        for row in database.get_course_counts(db_path=db_path)
    )
