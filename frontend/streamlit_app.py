"""
TaxSathi - Streamlit chat interface.
Connects to the Flask backend running on localhost:5000.
"""
from __future__ import annotations
import streamlit as st
import requests
import json
from datetime import datetime

API_BASE = "http://127.0.0.1:5000"


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="TaxSathi - Indian Tax Planning Assistant",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "profile_loaded" not in st.session_state:
    st.session_state.profile_loaded = False


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def api_post(endpoint: str, payload: dict) -> dict | None:
    try:
        r = requests.post(f"{API_BASE}{endpoint}", json=payload, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to TaxSathi backend. Run: python run.py")
        return None
    except requests.exceptions.HTTPError as e:
        st.error(f"API error: {e.response.text}")
        return None
    except Exception as e:
        st.error(f"Error: {e}")
        return None


def api_get(endpoint: str) -> dict | None:
    try:
        r = requests.get(f"{API_BASE}{endpoint}", timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to TaxSathi backend. Run: python run.py")
        return None
    except Exception as e:
        st.error(f"Error: {e}")
        return None


def api_patch(endpoint: str, payload: dict) -> dict | None:
    try:
        r = requests.patch(f"{API_BASE}{endpoint}", json=payload, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Error: {e}")
        return None


# ---------------------------------------------------------------------------
# Sidebar: Profile & Tools
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("TaxSathi")
    st.caption("Personal Indian Tax Planning Assistant | FY 2024-25")
    st.divider()

    # ---- Quick Tax Comparison ----
    st.subheader("Quick Regime Compare")
    with st.expander("Enter salary details", expanded=False):
        with st.form("quick_compare_form"):
            basic = st.number_input("Basic Salary (Annual)", min_value=0, value=600000, step=10000)
            hra = st.number_input("HRA Received (Annual)", min_value=0, value=240000, step=5000)
            special = st.number_input("Special Allowance (Annual)", min_value=0, value=200000, step=5000)
            bonus = st.number_input("Bonus (Annual)", min_value=0, value=50000, step=10000)
            rent_paid = st.number_input("Annual Rent Paid", min_value=0, value=180000, step=5000)
            city = st.selectbox("City Type", ["non_metro", "metro"])
            age_cat = st.selectbox("Age Category", ["general", "senior", "super_senior"])

            st.markdown("**Section 80C Investments**")
            epf = st.number_input("EPF (Employee)", min_value=0, value=72000, step=1000)
            ppf = st.number_input("PPF", min_value=0, value=0, step=5000)
            elss = st.number_input("ELSS", min_value=0, value=0, step=5000)
            other_80c = st.number_input("Other 80C", min_value=0, value=0, step=5000)

            nps_add = st.number_input("NPS Additional (80CCD(1B))", min_value=0, value=0, step=5000)
            hi_self = st.number_input("Health Insurance - Self (80D)", min_value=0, value=15000, step=1000)
            hi_parents = st.number_input("Health Insurance - Parents (80D)", min_value=0, value=0, step=1000)

            submitted = st.form_submit_button("Compare Regimes", type="primary")

        if submitted:
            payload = {
                "basic_salary": basic,
                "hra_received": hra,
                "special_allowance": special,
                "bonus": bonus,
                "annual_rent_paid": rent_paid,
                "city_type": city,
                "age_category": age_cat,
                "employee_pf_contribution": epf,
                "ppf": ppf,
                "elss": elss,
                "other_80c": other_80c,
                "nps_additional": nps_add,
                "health_insurance_self": hi_self,
                "health_insurance_parents": hi_parents,
            }
            result = api_post("/api/compute/compare", payload)
            if result and "error" not in result:
                st.success(f"**Recommended: {result['recommended_regime'].upper()} REGIME**")
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Old Regime Tax", f"₹{result['old_tax']:,.0f}")
                with col2:
                    st.metric("New Regime Tax", f"₹{result['new_tax']:,.0f}")
                savings = result['savings']
                favor = result['savings_in_favor_of']
                st.info(f"**Save ₹{savings:,.0f}** with {favor.upper()} regime")
            elif result:
                st.error(result.get("error", "Calculation error"))

    # ---- Upcoming Deadlines ----
    st.divider()
    st.subheader("Upcoming Deadlines")
    if st.button("Check Deadlines"):
        dl_result = api_get("/api/deadlines")
        if dl_result and "upcoming_deadlines" in dl_result:
            for dl in dl_result["upcoming_deadlines"]:
                days = dl["days_remaining"]
                color = "red" if days <= 15 else "orange" if days <= 30 else "green"
                st.markdown(
                    f"**:{color}[{dl['date']}]** ({days} days)  \n{dl['description']}"
                )
        else:
            st.info("Could not fetch deadlines")

    # ---- New Chat ----
    st.divider()
    if st.button("New Chat", use_container_width=True):
        st.session_state.session_id = None
        st.session_state.messages = []
        st.rerun()


# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------

st.title("TaxSathi")
st.caption("Ask anything about Indian income tax, deductions, capital gains, or regime comparison.")

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input
if prompt := st.chat_input("Ask about your taxes... (e.g., 'Which regime is better for me?')"):
    # Display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get response from backend
    with st.chat_message("assistant"):
        with st.spinner("Calculating..."):
            result = api_post("/api/chat", {
                "message": prompt,
                "session_id": st.session_state.session_id,
            })

        if result:
            st.session_state.session_id = result.get("session_id")
            response_text = result.get("response", "Sorry, I could not generate a response.")

            # Show verification warnings if any
            warnings = result.get("verification_warnings", [])
            if warnings:
                for w in warnings:
                    st.warning(w)

            st.markdown(response_text)
            st.session_state.messages.append({"role": "assistant", "content": response_text})

            # Show model info subtly
            if result.get("model"):
                st.caption(f"Model: {result['model']}")
        else:
            error_msg = "Failed to connect to TaxSathi backend. Make sure it's running."
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})

# ---------------------------------------------------------------------------
# Bottom hint
# ---------------------------------------------------------------------------
if not st.session_state.messages:
    st.info(
        "**Try asking:**\n"
        "- 'Should I choose old or new income tax regime?'\n"
        "- 'I sold 100 shares of TCS, what is my capital gains tax?'\n"
        "- 'How can I save more tax this year?'\n"
        "- 'When is my next advance tax due?'\n"
        "- 'Is HRA better or home loan for me?'"
    )
