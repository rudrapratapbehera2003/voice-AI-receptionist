"""Nimis patient shell. Conversations are handled by the ephemeral WebSocket receptionist."""
from pathlib import Path
import sys
from datetime import date

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
import streamlit as st
from sqlalchemy import text
from voice_receptionist.db.session import init_db, open_session
from voice_receptionist.db.models import User
from voice_receptionist.services.auth import register_patient, authenticate_user, refresh_principal
from voice_receptionist.modules.appointment.service import AppointmentService
from voice_receptionist.modules.token_vault.service import TokenVault
from voice_receptionist.api.security import issue_ws_ticket
from voice_receptionist.core.config import get_settings

st.set_page_config(page_title="Nimis Medical Receptionist", page_icon="✚", layout="wide")
init_db()
if "user_id" not in st.session_state: st.session_state.user_id = None
_vault = TokenVault()
_appointments = AppointmentService(_vault)


def auth():
    st.title("✚ Nimis Medical Receptionist")
    st.write("Your receptionist for doctor discovery, appointment booking, visit history and hospital FAQs.")
    login, signup = st.tabs(["Sign in", "Patient signup"])
    with login:
        with st.form("patient_login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            go = st.form_submit_button("Sign in")
        if go:
            with open_session() as db:
                user = authenticate_user(db, email, password)
            if user:
                st.session_state.user_id = user.id
                st.rerun()
            else:
                st.error("Invalid email or password.")
    with signup:
        with st.form("patient_signup"):
            name = st.text_input("Full name")
            phone = st.text_input("Mobile number")
            email = st.text_input("Email")
            password = st.text_input("Password (10+ characters)", type="password")
            go = st.form_submit_button("Create patient account")
        if go:
            try:
                with open_session() as db:
                    user = register_patient(db, name, email, phone, password)
                st.session_state.user_id = user.id
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


def main():
    if st.session_state.user_id is None:
        auth()
        return
    with open_session() as db:
        principal = refresh_principal(db, st.session_state.user_id)
        if not principal:
            st.session_state.user_id = None
            st.rerun()
        user = db.get(User, principal.id)
        role = user.role
    if role != "patient":
        st.error("This interface is reserved for the patient receptionist experience.")
        if st.button("Sign out"):
            _vault.purge("streamlit-" + str(user.id))
            st.session_state.user_id = None
            st.rerun()
        return
    st.title("Welcome to Nimis, " + user.full_name.split()[0])
    st.write("I can help you find a doctor, book an appointment, check your appointments and answer hospital FAQs.")
    st.caption(
        "Voice status: browser microphone and automatic spoken replies are available through the live receptionist client.")
    settings = get_settings()
    if not settings.ws_ticket_secret:
        st.error("Configure WS_TICKET_SECRET in .env before starting the live voice API.")
    else:
        ticket = issue_ws_ticket(user.id, role)
        st.link_button("Open live Nimis receptionist",
                       settings.nimis_api_base_url.rstrip("/") + "/receptionist?ticket=" + ticket)
    st.info(
        "The live receptionist uses an ephemeral session. Conversation text and audio are not stored in PostgreSQL.")
    a, b = st.columns(2)
    with a:
        st.subheader("My appointments")
        with open_session() as db:
            items = _appointments.patient_appointments(db, "streamlit-" + str(user.id), user.id)
        groups = {"Past": [], "Today": [], "Upcoming": []}
        for item in items:
            day = date.fromisoformat(item["visit_date"])
            groups["Past" if day < date.today() else "Today" if day == date.today() else "Upcoming"].append(item)
        for label, rows in groups.items():
            st.markdown("**" + label + "**")
            for item in rows:
                with st.container(border=True):
                    st.write(str(item["visit_date"]) + " · " + str(item["slot_time"]) + " · " + item["doctor"])
                    st.caption(item["department"] + " · " + item["status"] + " · " + item["confirmation_code"])
            if not rows: st.caption("No appointments.")
    with b:
        st.subheader("My medical summaries")
        with open_session() as db:
            rows = db.execute(text(
                "SELECT summary_text,created_at FROM medical_summaries WHERE patient_id=:uid ORDER BY created_at DESC"),
                              {"uid": user.id}).mappings()
            summaries = list(rows)
        for row in summaries: st.write(row["summary_text"])
        if not summaries: st.caption("No visit summaries are linked to your account.")
    with st.sidebar:
        st.caption(user.full_name + " · patient")
        if st.button("Sign out"):
            st.session_state.user_id = None
            st.rerun()
        with st.expander("Debug panel"):
            st.write({"database": "PostgreSQL", "user_id": user.id, "role_verified": role,
                      "receptionist_api": settings.nimis_api_base_url, "llm": settings.ollama_model})


if __name__ == "__main__": main()
