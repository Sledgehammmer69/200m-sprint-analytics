import streamlit as st
import pandas as pd
from datetime import datetime

from dashboard.snowflake_connection import get_connection


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="200m Sprint Analytics",
    page_icon="🏃",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    [data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.2);
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        font-size: 0.9rem;
    }

    h1 {
        font-weight: 750;
    }

    h2 {
        padding-top: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🏃 200m Sprint Analytics")
st.caption(
    "Personal training performance | "
    "Snowflake + dbt + Streamlit"
)


# --------------------------------------------------
# DATA CONNECTION
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_data():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM SPRINT_DB.ANALYTICS.FCT_SPRINT_SESSION_SUMMARY
            ORDER BY TRAINING_DATE
        """)

        summary_columns = [
            col[0].lower() for col in cursor.description
        ]

        summary = pd.DataFrame(
            cursor.fetchall(),
            columns=summary_columns,
        )

        cursor.execute("""
            SELECT *
            FROM SPRINT_DB.ANALYTICS.STG_SPRINT__ATTEMPTS
            ORDER BY SESSION_ID, SET_NUMBER
        """)

        attempt_columns = [
            col[0].lower() for col in cursor.description
        ]

        attempts = pd.DataFrame(
            cursor.fetchall(),
            columns=attempt_columns,
        )

        cursor.close()

        return summary, attempts

    finally:
        conn.close()


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

try:
    summary, attempts = load_data()

    if summary.empty:
        st.warning("No training sessions found.")
        st.stop()

    summary["training_date"] = pd.to_datetime(
        summary["training_date"]
    )

    # --------------------------------------------------
    # SIDEBAR FILTERS
    # --------------------------------------------------

    st.sidebar.title("Dashboard Controls")

    if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
        load_data.clear()
        st.rerun()

    st.sidebar.divider()

    st.sidebar.subheader("Filters")

    statuses = sorted(
        summary["status"].dropna().unique()
    )

    selected_statuses = st.sidebar.multiselect(
        "Training Status",
        options=statuses,
        default=statuses,
    )

    min_date = summary["training_date"].min().date()
    max_date = summary["training_date"].max().date()

    selected_dates = st.sidebar.date_input(
        "Training Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------

    filtered_summary = summary[
        summary["status"].isin(selected_statuses)
    ].copy()

    if isinstance(selected_dates, (tuple, list)):
        if len(selected_dates) == 2:
            start_date, end_date = selected_dates

            filtered_summary = filtered_summary[
                filtered_summary["training_date"].dt.date.between(
                    start_date,
                    end_date,
                )
            ]

    filtered_attempts = attempts[
        attempts["session_id"].isin(
            filtered_summary["session_id"]
        )
    ].copy()

    if filtered_summary.empty:
        st.info("No sessions match the selected filters.")
        st.stop()

    # --------------------------------------------------
    # KPI SECTION
    # --------------------------------------------------

    st.subheader("Training Overview")

    total_sessions = len(filtered_summary)
    total_attempts = len(filtered_attempts)

    average_steps = (
        filtered_attempts["steps_to_complete"].mean()
        if not filtered_attempts.empty
        else None
    )

    latest_session = filtered_summary["training_date"].max()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Training Sessions",
        total_sessions,
    )

    col2.metric(
        "Total Attempts",
        total_attempts,
    )

    col3.metric(
        "Average Steps",
        f"{average_steps:.2f}" if average_steps is not None else "N/A",
    )

    col4.metric(
        "Latest Session",
        latest_session.strftime("%d %b %Y"),
    )

    st.divider()

    # --------------------------------------------------
    # TRAINING PROGRESSION
    # --------------------------------------------------

    st.subheader("Training Progression")

    st.caption(
        "Steps recorded for each attempt across training sessions."
    )

    if not filtered_attempts.empty:

        progression = filtered_attempts.pivot_table(
            index="set_number",
            columns="session_id",
            values="steps_to_complete",
            aggfunc="mean",
        ).sort_index()

        st.line_chart(
            progression,
            x_label="Attempt Number",
            y_label="Steps to Complete",
        )

    else:
        st.info("No attempt records available.")

    st.divider()

    # --------------------------------------------------
    # SESSION COMPARISON
    # --------------------------------------------------

    st.subheader("Session Comparison")

    comparison = filtered_summary.set_index("session_id")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Average Steps per Session**")

        st.bar_chart(
            comparison[["avg_steps"]],
            y_label="Average Steps",
        )

    with col2:
        st.markdown("**Lowest Steps per Session**")

        st.bar_chart(
            comparison[["lowest_steps"]],
            y_label="Lowest Steps",
        )

    st.divider()

    # --------------------------------------------------
    # SESSION SUMMARY
    # --------------------------------------------------

    st.subheader("Training History")

    display_columns = [
        "session_id",
        "training_date",
        "status",
        "total_attempts",
        "avg_steps",
        "lowest_steps",
        "highest_steps",
        "final_minus_first_steps",
    ]

    st.dataframe(
        filtered_summary[display_columns],
        use_container_width=True,
        hide_index=True,
    )

    st.divider()

    # --------------------------------------------------
    # ATTEMPT DETAILS
    # --------------------------------------------------

    st.subheader("Attempt Details")

    st.dataframe(
        filtered_attempts,
        use_container_width=True,
        hide_index=True,
    )

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    st.divider()

    st.caption(
        f"Source: Snowflake | Database: SPRINT_DB | "
        f"Last page refresh: {datetime.now().strftime('%d %b %Y, %H:%M:%S')}"
    )

except Exception as error:

    st.error("Unable to load dashboard data.")
    st.exception(error)
