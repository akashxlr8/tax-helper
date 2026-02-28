"""
/api/profile and /api/compute endpoints.
"""
from __future__ import annotations
from flask import Blueprint, request, jsonify

from app.db import get_connection, get_or_create_user, update_user, get_or_create_financial_year, update_financial_year
from app.config import Config
from app.api.tool_executor import execute_tool

profile_bp = Blueprint("profile", __name__)
compute_bp = Blueprint("compute", __name__)


# ---------------------------------------------------------------------------
# Profile endpoints
# ---------------------------------------------------------------------------

@profile_bp.route("/api/profile", methods=["GET"])
def get_profile():
    conn = get_connection(Config.DB_PATH)
    user = get_or_create_user(conn)
    fy = get_or_create_financial_year(conn, Config.ASSESSMENT_YEAR)
    return jsonify({"user": dict(user), "financial_year": dict(fy)})


@profile_bp.route("/api/profile/user", methods=["PATCH"])
def update_user_profile():
    data = request.get_json(force=True)
    conn = get_connection(Config.DB_PATH)
    user = update_user(conn, data)
    return jsonify(user)


@profile_bp.route("/api/profile/financial-year", methods=["PATCH"])
def update_fy_profile():
    data = request.get_json(force=True)
    ay = data.pop("assessment_year", Config.ASSESSMENT_YEAR)
    conn = get_connection(Config.DB_PATH)
    fy = update_financial_year(conn, ay, data)
    return jsonify(fy)


# ---------------------------------------------------------------------------
# Compute endpoints (direct, no LLM)
# ---------------------------------------------------------------------------

@compute_bp.route("/api/compute/compare", methods=["POST"])
def compute_compare():
    """Direct tax regime comparison without LLM."""
    data = request.get_json(force=True)
    result = execute_tool("compare_tax_regimes", data)
    return jsonify(result)


@compute_bp.route("/api/compute/hra", methods=["POST"])
def compute_hra():
    data = request.get_json(force=True)
    result = execute_tool("compute_hra_exemption", data)
    return jsonify(result)


@compute_bp.route("/api/compute/capital-gains", methods=["POST"])
def compute_cg():
    data = request.get_json(force=True)
    result = execute_tool("compute_capital_gains_tax", data)
    return jsonify(result)


@compute_bp.route("/api/compute/deductions", methods=["POST"])
def compute_deductions():
    data = request.get_json(force=True)
    result = execute_tool("get_deduction_utilization", data)
    return jsonify(result)


@compute_bp.route("/api/deadlines", methods=["GET"])
def get_deadlines():
    result = execute_tool("get_upcoming_deadlines", {})
    return jsonify(result)
