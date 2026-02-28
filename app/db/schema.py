"""
SQLite schema: create tables if they don't exist.
"""
from __future__ import annotations
import sqlite3

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS user (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    pan_hash TEXT,
    date_of_birth TEXT,
    age_category TEXT DEFAULT 'general'
        CHECK(age_category IN ('general', 'senior', 'super_senior')),
    residential_status TEXT DEFAULT 'resident'
        CHECK(residential_status IN ('resident', 'rnor', 'non_resident')),
    city_type TEXT DEFAULT 'non_metro'
        CHECK(city_type IN ('metro', 'non_metro')),
    preferred_regime TEXT DEFAULT 'auto'
        CHECK(preferred_regime IN ('old', 'new', 'auto')),
    is_parents_senior INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS family_member (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES user(id),
    name TEXT NOT NULL,
    relationship TEXT CHECK(relationship IN
        ('spouse', 'father', 'mother', 'son', 'daughter', 'huf')),
    date_of_birth TEXT,
    age_category TEXT DEFAULT 'general',
    has_independent_income INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS financial_year (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES user(id),
    assessment_year TEXT NOT NULL,
    financial_year TEXT NOT NULL,
    -- Salary components
    basic_salary REAL DEFAULT 0,
    hra_received REAL DEFAULT 0,
    dearness_allowance REAL DEFAULT 0,
    special_allowance REAL DEFAULT 0,
    lta REAL DEFAULT 0,
    lta_exemption_claimed REAL DEFAULT 0,
    bonus REAL DEFAULT 0,
    perquisites_value REAL DEFAULT 0,
    employer_pf_contribution REAL DEFAULT 0,
    employer_nps_contribution REAL DEFAULT 0,
    professional_tax REAL DEFAULT 0,
    -- Other income
    savings_interest REAL DEFAULT 0,
    fd_interest REAL DEFAULT 0,
    rental_income_gross REAL DEFAULT 0,
    home_loan_interest_let_out REAL DEFAULT 0,
    family_pension REAL DEFAULT 0,
    other_income REAL DEFAULT 0,
    annual_rent_paid REAL DEFAULT 0,
    -- Deductions (80C sub-items)
    ppf REAL DEFAULT 0,
    elss REAL DEFAULT 0,
    lic_premium REAL DEFAULT 0,
    fd_5yr REAL DEFAULT 0,
    nsc REAL DEFAULT 0,
    sukanya_samriddhi REAL DEFAULT 0,
    scss REAL DEFAULT 0,
    tuition_fees REAL DEFAULT 0,
    home_loan_principal REAL DEFAULT 0,
    employee_pf_contribution REAL DEFAULT 0,
    employee_nps_self REAL DEFAULT 0,
    ulip REAL DEFAULT 0,
    other_80c REAL DEFAULT 0,
    -- Other deductions
    nps_additional REAL DEFAULT 0,
    health_insurance_self REAL DEFAULT 0,
    health_insurance_parents REAL DEFAULT 0,
    preventive_health_check REAL DEFAULT 0,
    medical_expenditure_parents_senior REAL DEFAULT 0,
    education_loan_interest REAL DEFAULT 0,
    donation_100pct REAL DEFAULT 0,
    donation_50pct REAL DEFAULT 0,
    savings_interest_deduction REAL DEFAULT 0,
    home_loan_interest_self_occupied REAL DEFAULT 0,
    rent_paid_80gg REAL DEFAULT 0,
    -- Computed results (cached after calculation)
    computed_old_tax REAL,
    computed_new_tax REAL,
    computed_recommended_regime TEXT,
    computed_at TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(user_id, assessment_year)
);

CREATE TABLE IF NOT EXISTS chat_session (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES user(id),
    started_at TEXT DEFAULT (datetime('now')),
    topic TEXT
);

CREATE TABLE IF NOT EXISTS chat_message (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES chat_session(id),
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system', 'tool')),
    content TEXT NOT NULL,
    tool_calls TEXT,
    tool_call_id TEXT,
    rag_sources TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_chat_message_session
    ON chat_message(session_id, created_at);
"""


def initialize_schema(conn: sqlite3.Connection) -> None:
    """Create all tables if they don't exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()
