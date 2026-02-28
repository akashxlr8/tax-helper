"""
/api/chat endpoint - orchestrates LLM + tool calls.
"""
from __future__ import annotations
import json
import logging
from flask import Blueprint, request, jsonify, current_app

from app.llm.client import Message, get_llm_client
from app.llm.system_prompt import build_system_prompt
from app.llm.tools import TOOLS
from app.llm.pii_scrubber import scrub_pii
from app.llm.verifier import verify_response
from app.api.tool_executor import execute_tool
from app.db import (
    get_connection, get_or_create_user,
    create_chat_session, save_message, get_session_messages,
)
from app.config import Config

chat_bp = Blueprint("chat", __name__)
logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 5  # Prevent infinite tool call loops


@chat_bp.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    user_message = data.get("message", "").strip()
    session_id = data.get("session_id")

    if not user_message:
        return jsonify({"error": "message is required"}), 400

    conn = get_connection(Config.DB_PATH)
    user = get_or_create_user(conn)

    # Create or reuse session
    if not session_id:
        session_id = create_chat_session(conn, topic=user_message[:50])

    # Load conversation history
    history = get_session_messages(conn, session_id)

    # Build LLM message list
    system_prompt = build_system_prompt(user_profile={
        "name": user.get("name"),
        "age_category": user.get("age_category"),
        "city_type": user.get("city_type"),
        "assessment_year": Config.ASSESSMENT_YEAR,
    })

    messages: list[Message] = [Message(role="system", content=system_prompt)]

    # Replay history
    for h in history:
        messages.append(Message(
            role=h["role"],
            content=h["content"],
            tool_calls=h.get("tool_calls"),
            tool_call_id=h.get("tool_call_id"),
        ))

    # Append new user message
    scrubbed_user = scrub_pii(user_message, user.get("name"))
    messages.append(Message(role="user", content=scrubbed_user))
    save_message(conn, session_id, "user", user_message)  # Save original (local)

    # Get LLM client
    try:
        llm = get_llm_client(Config.LLM_PROVIDER, Config.get_api_key(), Config.get_model())
    except ImportError as e:
        return jsonify({"error": str(e)}), 500

    # Agentic loop: LLM may call tools multiple times
    tool_results_for_verifier: dict = {}

    for _round in range(MAX_TOOL_ROUNDS):
        response = llm.chat(messages, tools=TOOLS)

        if response.finish_reason == "tool_calls" and response.tool_calls:
            # Save assistant message with tool calls
            messages.append(Message(
                role="assistant",
                content=response.content or "",
                tool_calls=response.tool_calls,
            ))
            save_message(
                conn, session_id, "assistant",
                response.content or "",
                tool_calls=response.tool_calls,
            )

            # Execute each tool call
            for tc in response.tool_calls:
                tool_result = execute_tool(tc["name"], tc["arguments"])
                tool_result_str = json.dumps(tool_result, default=str)

                # Cache computed values for verifier
                if tc["name"] == "compare_tax_regimes":
                    tool_results_for_verifier.update({
                        "old_tax": tool_result.get("old_tax"),
                        "new_tax": tool_result.get("new_tax"),
                        "savings": tool_result.get("savings"),
                    })

                messages.append(Message(
                    role="tool",
                    content=tool_result_str,
                    tool_call_id=tc["id"],
                ))
                save_message(
                    conn, session_id, "tool",
                    tool_result_str,
                    tool_call_id=tc["id"],
                )
        else:
            # Final response from LLM
            final_text = response.content or "I couldn't generate a response. Please try again."

            # Verify response against tool outputs
            verified_text, warnings = verify_response(final_text, tool_results_for_verifier)

            if warnings:
                logger.warning("Verification warnings: %s", warnings)

            save_message(conn, session_id, "assistant", verified_text)

            return jsonify({
                "response": verified_text,
                "session_id": session_id,
                "model": response.model,
                "usage": response.usage,
                "verification_warnings": warnings,
            })

    return jsonify({"error": "Tool call loop exceeded maximum rounds"}), 500


@chat_bp.route("/api/sessions", methods=["GET"])
def get_sessions():
    conn = get_connection(Config.DB_PATH)
    from app.db.repositories import get_recent_sessions
    sessions = get_recent_sessions(conn)
    return jsonify(sessions)


@chat_bp.route("/api/sessions/<int:session_id>/messages", methods=["GET"])
def get_messages(session_id: int):
    conn = get_connection(Config.DB_PATH)
    messages = get_session_messages(conn, session_id)
    return jsonify(messages)
