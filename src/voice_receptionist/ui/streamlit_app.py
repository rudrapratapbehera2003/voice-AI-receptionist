"""Streamlit entry point."""
import streamlit as st
from voice_receptionist.core.config import get_settings
from voice_receptionist.core.health import get_health_status
from voice_receptionist.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
st.set_page_config(page_title=settings.name, page_icon="🎙️", layout="centered")
st.title("Voice AI Receptionist")
st.caption("Tenant-aware receptionist assistant — foundation milestone")
with st.sidebar:
    st.subheader("Runtime")
    st.write(f"Environment: **{settings.env}**")
    st.write("LLM provider: **Ollama (planned)**")
    st.code(settings.ollama_model)
st.info("The foundation is ready. Authentication, knowledge retrieval, LLM responses, and voice I/O are next.")
with st.expander("Application health", expanded=True):
    st.json(get_health_status(settings))
st.subheader("Receptionist chat")
st.text_input("Your message", placeholder="For example: What are your business hours?", disabled=True, help="Chat will be enabled after conversation and RAG services are implemented.")
