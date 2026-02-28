"""
Data access layer. Single file for Phase 1 scope.
"""
from __future__ import annotations
import sqlite3
import json
from datetime import datetime


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

def get_or_create_user(conn: sqlite3.Connection, name: str = "Default User") -> dict:
    """Get the single user (personal app) or create if not exists."""
    row = conn.execute("SELECT * FROM user WHERE id = 1").fetchone()
    if row:
        return dict(row)
    conn.execute(
        "INSERT INTO user (id, name) VALUES (1, ?)", (name,)
    )
    conn.commit()
    return dict(conn.execute("SELECT * FROM user WHERE id = 1").fetchone())


def update_user(conn: sqlite3.Connection, updates: dict) -> dict:
    """Update user fields."""
    allowed = {
        "name", "age_category", "city_type", "preferred_regime",
        "is_parents_senior", "date_of_birth", "residential_status",
    }
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return get_or_create_user(conn)
    set_clause = ", ".join(f"{k} = ?" for k in filtered)
    set_clause += ", updated_at = datetime('now')"
    conn.execute(
        f"UPDATE user SET {set_clause} WHERE id = 1", list(filtered.values())
    )
    conn.commit()
    return dict(conn.execute("SELECT * FROM user WHERE id = 1").fetchone())


# ---------------------------------------------------------------------------
# Financial Year
# ---------------------------------------------------------------------------

def get_or_create_financial_year(
    conn: sqlite3.Connection, assessment_year: str = "AY2025-26"
) -> dict:
    """Get or create financial year record for user id=1."""
    row = conn.execute(
        "SELECT * FROM financial_year WHERE user_id = 1 AND assessment_year = ?",
        (assessment_year,),
    ).fetchone()
    if row:
        return dict(row)
    fy = assessment_year.replace("AY", "FY").replace("-", "-").replace("AY", "FY")
    # Convert AY2025-26 -> FY2024-25
    parts = assessment_year.replace("AY", "").split("-")
    fy_string = f"FY{int(parts[0])-1}-{parts[1]}"
    conn.execute(
        "INSERT INTO financial_year (user_id, assessment_year, financial_year) VALUES (1, ?, ?)",
        (assessment_year, fy_string),
    )
    conn.commit()
    return dict(
        conn.execute(
            "SELECT * FROM financial_year WHERE user_id = 1 AND assessment_year = ?",
            (assessment_year,),
        ).fetchone()
    )


def update_financial_year(
    conn: sqlite3.Connection, assessment_year: str, updates: dict
) -> dict:
    """Update financial year fields."""
    allowed_fields = {
        "basic_salary", "hra_received", "dearness_allowance", "special_allowance",
        "lta", "lta_exemption_claimed", "bonus", "perquisites_value",
        "employer_pf_contribution", "employer_nps_contribution", "professional_tax",
        "savings_interest", "fd_interest", "rental_income_gross",
        "home_loan_interest_let_out", "family_pension", "other_income", "annual_rent_paid",
        "ppf", "elss", "lic_premium", "fd_5yr", "nsc", "sukanya_samriddhi",
        "scss", "tuition_fees", "home_loan_principal", "employee_pf_contribution",
        "employee_nps_self", "ulip", "other_80c",
        "nps_additional", "health_insurance_self", "health_insurance_parents",
        "preventive_health_check", "medical_expenditure_parents_senior",
        "education_loan_interest", "donation_100pct", "donation_50pct",
        "savings_interest_deduction", "home_loan_interest_self_occupied", "rent_paid_80gg",
        "computed_old_tax", "computed_new_tax", "computed_recommended_regime",
    }
    filtered = {k: v for k, v in updates.items() if k in allowed_fields}
    if not filtered:
        return get_or_create_financial_year(conn, assessment_year)
    if "computed_old_tax" in filtered or "computed_new_tax" in filtered:
        filtered["computed_at"] = datetime.now().isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in filtered)
    set_clause += ", updated_at = datetime('now')"
    conn.execute(
        f"UPDATE financial_year SET {set_clause} WHERE user_id = 1 AND assessment_year = ?",
        list(filtered.values()) + [assessment_year],
    )
    conn.commit()
    return dict(
        conn.execute(
            "SELECT * FROM financial_year WHERE user_id = 1 AND assessment_year = ?",
            (assessment_year,),
        ).fetchone()
    )


# ---------------------------------------------------------------------------
# Chat history
# ---------------------------------------------------------------------------

def create_chat_session(conn: sqlite3.Connection, topic: str | None = None) -> int:
    """Create a new chat session and return its id."""
    cursor = conn.execute(
        "INSERT INTO chat_session (user_id, topic) VALUES (1, ?)", (topic,)
    )
    conn.commit()
    return cursor.lastrowid


def save_message(
    conn: sqlite3.Connection,
    session_id: int,
    role: str,
    content: str,
    tool_calls: list | None = None,
    tool_call_id: str | None = None,
) -> None:
    conn.execute(
        "INSERT INTO chat_message (session_id, role, content, tool_calls, tool_call_id) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            session_id,
            role,
            content,
            json.dumps(tool_calls) if tool_calls else None,
            tool_call_id,
        ),
    )
    conn.commit()


def get_session_messages(
    conn: sqlite3.Connection, session_id: int
) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM chat_message WHERE session_id = ? ORDER BY created_at ASC",
        (session_id,),
    ).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        if d.get("tool_calls"):
            d["tool_calls"] = json.loads(d["tool_calls"])
        result.append(d)
    return result


def get_recent_sessions(conn: sqlite3.Connection, limit: int = 10) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM chat_session WHERE user_id = 1 "
        "ORDER BY started_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]
