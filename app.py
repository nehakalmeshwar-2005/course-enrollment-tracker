"""Streamlit interface for the Course Enrollment Tracker."""

from datetime import date

import pandas as pd
import streamlit as st

import database


st.set_page_config(
    page_title="Course Enrollment Tracker",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 14px;
        padding: 1rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
    }
    [data-testid="stMetricLabel"] {
        color: #475569;
        font-weight: 600;
    }
    .section-title {
        color: #0f172a;
        font-size: 1.25rem;
        font-weight: 700;
        margin: 0.5rem 0 0.75rem;
    }
    .subtle {
        color: #64748b;
        font-size: 0.95rem;
    }
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _records_dataframe(records):
    """Convert database rows into a display-ready pandas table."""
    if not records:
        return pd.DataFrame(
            columns=[
                "enrollment_id",
                "student_name",
                "course_name",
                "enroll_date",
                "status",
            ]
        )
    frame = pd.DataFrame(records)
    frame["enroll_date"] = pd.to_datetime(frame["enroll_date"])
    return frame[
        [
            "enrollment_id",
            "student_name",
            "course_name",
            "enroll_date",
            "status",
        ]
    ]


def _course_dataframe():
    """Convert course totals into a chart-ready pandas table."""
    rows = database.get_course_counts()
    return pd.DataFrame(rows).set_index("course_name")


def _show_empty(message):
    """Display a friendly empty-state message."""
    st.info(message)


def _render_dashboard():
    """Display summary metrics, chart, and recent records."""
    st.title("Course Enrollment Dashboard")
    st.caption("A quick overview of elective-course enrollment activity.")

    summary = database.get_dashboard_summary()
    course_counts = database.get_course_counts()
    top_courses = database.get_most_enrolled_courses()

    top_label = "No enrollments"
    if top_courses:
        top_label = " · ".join(
            item["course_name"] for item in top_courses
        )

    metric_columns = st.columns(4)
    metric_columns[0].metric(
        "Total Enrollments",
        summary["total_enrollments"],
    )
    metric_columns[1].metric(
        "Most Enrolled Course",
        top_label,
        help="All courses tied for the highest count are shown.",
    )
    metric_columns[2].metric(
        "Courses with Records",
        summary["course_count"],
    )
    metric_columns[3].metric(
        "Active Students",
        summary["active_students"],
        help="Distinct students whose status is Enrolled.",
    )

    st.markdown('<div class="section-title">Course-wise Enrollments</div>', unsafe_allow_html=True)
    if summary["total_enrollments"] == 0:
        _show_empty("No enrollment data yet. Add the first record to start the dashboard.")
    else:
        course_frame = pd.DataFrame(course_counts).set_index("course_name")
        st.bar_chart(course_frame["enrollment_count"], color="#2563eb")

    st.markdown('<div class="section-title">Recent Enrollments</div>', unsafe_allow_html=True)
    recent = database.get_recent_enrollments(limit=5)
    if not recent:
        _show_empty("Recent enrollments will appear here.")
    else:
        recent_frame = _records_dataframe(recent)
        st.dataframe(
            recent_frame,
            hide_index=True,
            use_container_width=True,
            column_config={
                "enrollment_id": "ID",
                "student_name": "Student",
                "course_name": "Course",
                "enroll_date": st.column_config.DateColumn(
                    "Enroll Date",
                    format="YYYY-MM-DD",
                ),
                "status": "Status",
            },
        )


def _render_add_enrollment():
    """Display the enrollment form and save validated records."""
    st.title("Add Enrollment")
    st.caption("Register a student for one elective course.")

    if st.session_state.pop("show_success", False):
        st.toast("Enrollment saved successfully!", icon="✅")

    form_version = st.session_state.setdefault("form_version", 0)
    form_key = f"enrollment_form_{form_version}"

    with st.form(form_key, clear_on_submit=False):
        left_column, right_column = st.columns(2)
        with left_column:
            student_name = st.text_input(
                "Student Name",
                placeholder="Enter the student's full name",
            )
            enroll_date = st.date_input(
                "Enroll Date",
                value=date.today(),
                min_value=date(2000, 1, 1),
                max_value=date.today(),
            )
        with right_column:
            course_name = st.selectbox(
                "Course",
                options=database.COURSES,
            )
            status = st.selectbox(
                "Status",
                options=database.STATUSES,
            )

        submitted = st.form_submit_button(
            "Save Enrollment",
            use_container_width=True,
            type="primary",
        )

    if submitted:
        try:
            database.add_enrollment(
                student_name=student_name,
                course_name=course_name,
                enroll_date=enroll_date.isoformat(),
                status=status,
            )
        except (ValueError, database.DuplicateEnrollmentError) as exc:
            st.error(str(exc))
        else:
            st.session_state["form_version"] = form_version + 1
            st.session_state["show_success"] = True
            st.rerun()


def _render_records():
    """Display searchable, filtered, sortable, downloadable records."""
    st.title("Enrollment Records")
    st.caption("Search and filter all enrollment records.")

    search_column, course_column = st.columns([2, 1])
    with search_column:
        search = st.text_input(
            "Search by student name",
            placeholder="Type a student name...",
        )
    with course_column:
        course_filter = st.selectbox(
            "Course",
            options=["All courses", *database.COURSES],
        )

    status_column, date_column, sort_column = st.columns([1, 2, 1])
    with status_column:
        status_filter = st.selectbox(
            "Status",
            options=["All statuses", *database.STATUSES],
        )
    with date_column:
        date_range = st.date_input(
            "Enroll date range",
            value=(),
        )
    with sort_column:
        sort_label = st.selectbox(
            "Sort by",
            options=[
                "Newest first",
                "Oldest first",
                "Student name",
                "Course name",
                "Status",
            ],
        )

    sort_options = {
        "Newest first": ("enrollment_id", "DESC"),
        "Oldest first": ("enrollment_id", "ASC"),
        "Student name": ("student_name", "ASC"),
        "Course name": ("course_name", "ASC"),
        "Status": ("status", "ASC"),
    }
    sort_column_name, sort_direction = sort_options[sort_label]

    start_date = ""
    end_date = ""
    if isinstance(date_range, tuple):
        if len(date_range) == 2:
            start_date, end_date = (
                date_range[0].isoformat(),
                date_range[1].isoformat(),
            )
        elif len(date_range) == 1:
            start_date = date_range[0].isoformat()
            end_date = start_date

    records = database.get_enrollments(
        search=search,
        course="" if course_filter == "All courses" else course_filter,
        status="" if status_filter == "All statuses" else status_filter,
        start_date=start_date,
        end_date=end_date,
        sort_column=sort_column_name,
        sort_direction=sort_direction,
    )

    st.markdown('<div class="section-title">Results</div>', unsafe_allow_html=True)
    if not records:
        _show_empty("No records match these filters.")
        return

    frame = _records_dataframe(records)
    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True,
        column_config={
            "enrollment_id": "ID",
            "student_name": "Student",
            "course_name": "Course",
            "enroll_date": st.column_config.DateColumn(
                "Enroll Date",
                format="YYYY-MM-DD",
            ),
            "status": "Status",
        },
    )

    csv_data = frame.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download CSV",
        data=csv_data,
        file_name="course_enrollments.csv",
        mime="text/csv",
        use_container_width=False,
    )


def _render_analytics():
    """Display course, status, and time-based analytics."""
    st.title("Enrollment Analytics")
    st.caption("Explore course demand, status distribution, and trends.")

    course_frame = _course_dataframe()
    if course_frame.empty or course_frame["enrollment_count"].sum() == 0:
        _show_empty("Add enrollment records to unlock analytics.")
        return

    st.markdown('<div class="section-title">Course-wise Enrollment Count</div>', unsafe_allow_html=True)
    table_column, chart_column = st.columns([1, 2])
    with table_column:
        st.dataframe(
            course_frame.reset_index(),
            hide_index=True,
            use_container_width=True,
            column_config={
                "course_name": "Course",
                "enrollment_count": st.column_config.NumberColumn(
                    "Enrollments",
                    format="%d",
                ),
            },
        )
    with chart_column:
        st.bar_chart(
            course_frame["enrollment_count"],
            color="#2563eb",
        )

    status_rows = database.get_status_counts()
    status_frame = pd.DataFrame(status_rows).set_index("status")
    timeline_rows = database.get_enrollment_timeline()
    timeline_frame = pd.DataFrame(timeline_rows)
    timeline_frame["enroll_date"] = pd.to_datetime(
        timeline_frame["enroll_date"]
    )
    timeline_frame = timeline_frame.set_index("enroll_date")

    status_column, timeline_column = st.columns(2)
    with status_column:
        st.markdown('<div class="section-title">Status Breakdown</div>', unsafe_allow_html=True)
        st.bar_chart(status_frame["enrollment_count"], color="#14b8a6")
    with timeline_column:
        st.markdown('<div class="section-title">Enrollments Over Time</div>', unsafe_allow_html=True)
        st.line_chart(timeline_frame["enrollment_count"], color="#7c3aed")


def main():
    """Initialize the database and route the selected sidebar page."""
    database.initialize_database()

    with st.sidebar:
        st.markdown("## 🎓 Enrollment Tracker")
        st.caption("College Department")
        page = st.radio(
            "Navigation",
            options=[
                "Dashboard",
                "Add Enrollment",
                "Records",
                "Analytics",
            ],
            label_visibility="collapsed",
        )
        st.divider()
        st.caption("SQLite • Streamlit • pandas")

    page_functions = {
        "Dashboard": _render_dashboard,
        "Add Enrollment": _render_add_enrollment,
        "Records": _render_records,
        "Analytics": _render_analytics,
    }
    page_functions[page]()


if __name__ == "__main__":
    main()
