"""
PII (Personally Identifiable Information) scrubber.
Removes sensitive identifiers before sending context to LLM API.
"""
from __future__ import annotations
import re


# Regex patterns for Indian PII
_PAN_PATTERN = re.compile(r'\b[A-Z]{5}[0-9]{4}[A-Z]\b')
_AADHAAR_PATTERN = re.compile(r'\b\d{4}\s?\d{4}\s?\d{4}\b')
_BANK_ACCOUNT_PATTERN = re.compile(r'\b\d{9,18}\b')
_PHONE_PATTERN = re.compile(r'\b(?:\+91[-\s]?)?[6-9]\d{9}\b')
_EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b')


def scrub_pii(text: str, user_name: str | None = None) -> str:
    """
    Replace PII tokens with safe placeholders.
    Applied to all text before sending to LLM API.
    """
    if not text:
        return text

    scrubbed = text

    # Replace user name if known
    if user_name and len(user_name) > 2:
        scrubbed = re.sub(re.escape(user_name), "[USER]", scrubbed, flags=re.IGNORECASE)

    # PAN card (e.g., ABCDE1234F)
    scrubbed = _PAN_PATTERN.sub("[PAN_REDACTED]", scrubbed)

    # Aadhaar (12 digits, may have spaces)
    scrubbed = _AADHAAR_PATTERN.sub("[AADHAAR_REDACTED]", scrubbed)

    # Phone numbers (10-digit starting with 6-9, optionally with +91)
    scrubbed = _PHONE_PATTERN.sub("[PHONE_REDACTED]", scrubbed)

    # Email
    scrubbed = _EMAIL_PATTERN.sub("[EMAIL_REDACTED]", scrubbed)

    # Bank account numbers (9-18 digit sequences) - applied AFTER Aadhaar
    # Be conservative: only redact standalone 9-18 digit numbers
    scrubbed = _BANK_ACCOUNT_PATTERN.sub("[ACCOUNT_REDACTED]", scrubbed)

    return scrubbed


def scrub_messages(messages: list[dict], user_name: str | None = None) -> list[dict]:
    """Scrub PII from all message content before sending to LLM."""
    scrubbed = []
    for msg in messages:
        new_msg = dict(msg)
        if isinstance(new_msg.get("content"), str):
            new_msg["content"] = scrub_pii(new_msg["content"], user_name)
        scrubbed.append(new_msg)
    return scrubbed
