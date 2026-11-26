from datetime import date, timedelta
from math import ceil
from pathlib import Path

import pandas as pd
from langchain_core.tools import tool


DATA_FILE = Path(__file__).resolve().parent / "data" / "deadlines.csv"
REQUIRED_COLUMNS = {
    "title",
    "course",
    "due_date",
    "estimated_hours",
    "priority",
    "description",
}


def _load_assignments() -> pd.DataFrame:
    if not DATA_FILE.is_file():
        raise FileNotFoundError("The assignment CSV file is missing.")
    try:
        assignments = pd.read_csv(DATA_FILE)
    except pd.errors.ParserError as error:
        raise ValueError("The assignment CSV could not be parsed.") from error

    missing_columns = REQUIRED_COLUMNS.difference(assignments.columns)
    if missing_columns:
        raise ValueError(
            "The assignment CSV is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )
    if assignments.empty:
        raise ValueError("The assignment CSV contains no assignments.")
    if assignments[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("The assignment CSV contains empty required values.")

    assignments["due_date"] = pd.to_datetime(
        assignments["due_date"], errors="coerce"
    ).dt.date
    assignments["estimated_hours"] = pd.to_numeric(
        assignments["estimated_hours"], errors="coerce"
    )
    if assignments["due_date"].isna().any():
        raise ValueError("The assignment CSV contains an invalid due date.")
    if (
        assignments["estimated_hours"].isna().any()
        or (assignments["estimated_hours"] <= 0).any()
    ):
        raise ValueError("Estimated hours must be positive numbers.")
    return assignments


def _find_assignment(title: str) -> pd.Series:
    if not title.strip():
        raise ValueError("Enter an assignment title.")
    assignments = _load_assignments()
    matches = assignments[
        assignments["title"].astype(str).str.casefold() == title.strip().casefold()
    ]
    if len(matches) != 1:
        raise ValueError(f"No unique assignment matches '{title.strip()}'.")
    return matches.iloc[0]


def _tool_error(error: Exception) -> str:
    return f"Error: {error}"


@tool
def upcoming_deadlines(days: int) -> str:
    """List assignment titles, courses, and due dates within 1 to 365 days."""
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 365:
        return "Error: days must be a whole number from 1 to 365."
    try:
        assignments = _load_assignments()
        today = date.today()
        last_day = today + timedelta(days=days)
        upcoming = assignments[
            (assignments["due_date"] >= today)
            & (assignments["due_date"] <= last_day)
        ].sort_values(["due_date", "title"])
        if upcoming.empty:
            return f"No assignments are due in the next {days} days."
        rows = [
            f"- {row.title} ({row.course}) - {row.due_date.isoformat()}"
            for row in upcoming.itertuples(index=False)
        ]
        return f"Upcoming assignments ({days} days):\n" + "\n".join(rows)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        return _tool_error(error)


@tool
def calculate_daily_hours(title: str) -> str:
    """Estimate daily study hours from an assignment's CSV workload and due date."""
    try:
        assignment = _find_assignment(title)
        today = date.today()
        days_remaining = (assignment["due_date"] - today).days
        if days_remaining < 0:
            return f"Error: the deadline for '{assignment['title']}' has passed."
        days_available = max(days_remaining, 1)
        hours_per_day = float(assignment["estimated_hours"]) / days_available
        return (
            f"{assignment['title']}: {float(assignment['estimated_hours']):g} estimated "
            f"hours over {days_available} available day(s), about "
            f"{hours_per_day:.2f} study hours per day."
        )
    except (OSError, ValueError, pd.errors.ParserError) as error:
        return _tool_error(error)


@tool
def draft_study_plan(title: str) -> str:
    """Draft a concise study routine using the assignment's CSV workload and deadline."""
    try:
        assignment = _find_assignment(title)
        today = date.today()
        days_remaining = (assignment["due_date"] - today).days
        if days_remaining < 0:
            return f"Error: the deadline for '{assignment['title']}' has passed."
        days_available = max(days_remaining, 1)
        total_hours = float(assignment["estimated_hours"])
        daily_hours = total_hours / days_available
        focus_blocks = max(1, ceil(daily_hours / 1.5))
        return (
            f"Suggested plan for {assignment['title']} ({assignment['course']}): "
            f"study about {daily_hours:.2f} hour(s) daily until "
            f"{assignment['due_date'].isoformat()}. Split each day into "
            f"{focus_blocks} focused block(s) of up to 90 minutes, with short breaks. "
            f"Prioritize this {assignment['priority']} priority assignment and reserve "
            "the final session for review."
        )
    except (OSError, ValueError, pd.errors.ParserError) as error:
        return _tool_error(error)


TOOLS = [upcoming_deadlines, calculate_daily_hours, draft_study_plan]
