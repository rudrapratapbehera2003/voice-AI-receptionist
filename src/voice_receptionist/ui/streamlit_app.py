"""Streamlit UI with direct-script import-path support."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
SRC=ROOT/"src"
if str(SRC) not in sys.path: sys.path.insert(0,str(SRC))
import streamlit as st
from sqlalchemy import select
from voice_receptionist.core.config import get_settings
from voice_receptionist.core.logging import configure_logging
from voice_receptionist.db.session import init_db,open_session
from voice_receptionist.db.models import Message,Conversation
from voice_receptionist.services.auth import register_user,authenticate_user,get_principal
from voice_receptionist.services.documents import ingest_document,list_documents,delete_document
from voice_receptionist.services.chat import answer_message,list_conversations,load_messages
from voice_receptionist.services.appointments import create_appointment,list_appointments,update_appointment_status
from voice_receptionist.services.voice import transcribe_audio,synthesize_speech
settings=get_settings(); configure_logging(settings.log_level)
st.set_page_config(page_title=settings.name,page_icon="🎙️",layout="wide"); init_db()
for key,default in (("user_id",None),("conversation_id",None),("picker_version",0),("voice_draft","")):
    if key not in st.session_state: st.session_state[key]=default

def auth_view():
    st.title("Voice AI Receptionist"); st.caption("A private workspace for knowledge-grounded customer conversations.")
    login,signup=st.tabs(["Sign in","Create workspace"])
    with login:
        with st.form("login"):
            email=st.text_input("Email"); password=st.text_input("Password",type="password"); submit=st.form_submit_button("Sign in",type="primary")
        if submit:
            with open_session() as db: user=authenticate_user(db,email,password)
            if user: st.session_state.user_id=user.id; st.rerun()
            else: st.error("Invalid email or password.")
    with signup:
        with st.form("signup"):
            name=st.text_input("Your name"); workspace=st.text_input("Business / workspace name"); email=st.text_input("Email")
            password=st.text_input("Password (10+ characters)",type="password"); confirm=st.text_input("Confirm password",type="password"); submit=st.form_submit_button("Create account",type="primary")
        if submit:
            if password!=confirm: st.error("Passwords do not match.")
            else:
                try:
                    with open_session() as db: user=register_user(db,name,email,password,workspace)
                    st.session_state.user_id=user.id; st.rerun()
                except ValueError as exc: st.error(str(exc))

def chat_page(user_id,tenant_id):
    st.subheader("Receptionist assistant")
    with open_session() as db: conversations=list_conversations(db,tenant_id,user_id)
    options=[None]+[c.id for c in conversations]; current=st.session_state.conversation_id
    if current not in options: current=None
    selected=st.selectbox("Conversation",options,index=options.index(current),format_func=lambda x:"＋ New conversation" if x is None else next((c.title for c in conversations if c.id==x),f"Conversation {x}"),key=f"conversation_{st.session_state.picker_version}")
    if selected!=st.session_state.conversation_id: st.session_state.conversation_id=selected
    if selected is not None:
        with open_session() as db: history=load_messages(db,tenant_id,selected)
        for msg in history:
            with st.chat_message(msg.role): st.markdown(msg.content)
    audio=st.audio_input("Voice input (optional)")
    if audio is not None and st.button("Transcribe recording"):
        try: st.session_state.voice_draft=transcribe_audio(audio.getvalue())
        except RuntimeError as exc: st.warning(str(exc))
    prompt=st.text_area("Message",value=st.session_state.voice_draft,height=100,placeholder="Ask about services, opening hours, policies, or submit an enquiry.")
    if st.button("Send",type="primary") and prompt.strip():
        try:
            with open_session() as db: conv,reply,sources=answer_message(db,tenant_id,user_id,selected,prompt)
            st.session_state.conversation_id=conv.id; st.session_state.picker_version+=1; st.session_state.voice_draft=""; st.rerun()
        except Exception as exc: st.error(f"Could not process message: {exc}")
    if st.button("Read latest answer aloud"):
        with open_session() as db:
            latest=db.scalar(select(Message).join(Conversation,Conversation.id==Message.conversation_id).where(Message.tenant_id==tenant_id,Message.role=="assistant",Conversation.user_id==user_id).order_by(Message.id.desc()))
        if latest:
            try: st.audio(synthesize_speech(latest.content),format="audio/mp3")
            except Exception as exc: st.warning(f"Speech synthesis unavailable: {exc}")

def main():
    if st.session_state.user_id is None: auth_view(); return
    with open_session() as db:
        user=get_principal(db,st.session_state.user_id)
        if user is None: st.session_state.user_id=None; st.rerun()
        user_id=user.id; tenant_id=user.tenant_id; full_name=user.full_name; email=user.email; workspace=user.tenant.name
    with st.sidebar:
        st.title("Receptionist"); st.caption(f"{workspace} · {full_name}"); page=st.radio("Workspace",["Chat","Knowledge base","Appointments","Settings"])
        if st.button("Sign out"): st.session_state.user_id=None; st.session_state.conversation_id=None; st.rerun()
        st.divider(); st.caption(f"Environment: {settings.env}")
    if page=="Chat": chat_page(user_id,tenant_id)
    elif page=="Knowledge base":
        st.subheader("Business knowledge base"); st.write("Upload FAQs, menus, policies, and service details for the assistant to reference.")
        upload=st.file_uploader("Document (TXT, MD, CSV, PDF, DOCX; max 10 MB)",type=["txt","md","csv","pdf","docx"])
        if upload and st.button("Index document",type="primary"):
            try:
                with open_session() as db: doc=ingest_document(db,tenant_id,upload.name,upload.getvalue())
                st.success(f"Indexed {doc.filename}.")
            except Exception as exc: st.error(str(exc))
        with open_session() as db: docs=list_documents(db,tenant_id)
        if not docs: st.info("No documents uploaded yet.")
        for doc in docs:
            left,right=st.columns([5,1]); left.write(f"**{doc.filename}** · {doc.created_at:%Y-%m-%d}")
            if right.button("Delete",key=f"delete_{doc.id}"):
                with open_session() as db: delete_document(db,tenant_id,doc.id)
                st.rerun()
    elif page=="Appointments":
        st.subheader("Appointment and enquiry requests")
        with st.form("appointment"):
            customer=st.text_input("Customer name"); phone=st.text_input("Mobile number"); requested=st.text_input("Requested date and time",placeholder="2027-01-15 14:30"); purpose=st.text_area("Purpose / details"); submit=st.form_submit_button("Record request",type="primary")
        if submit:
            try:
                with open_session() as db: create_appointment(db,tenant_id,customer,phone,requested,purpose)
                st.success("Request recorded. It is not a confirmed booking."); st.rerun()
            except ValueError as exc: st.error(str(exc))
        with open_session() as db: appointments=list_appointments(db,tenant_id)
        for item in appointments:
            with st.container(border=True):
                st.markdown(f"**{item.customer_name}** · {item.phone}"); st.write(f"{item.requested_at} · {item.purpose}")
                status=st.selectbox("Status",["requested","confirmed","cancelled","completed"],index=["requested","confirmed","cancelled","completed"].index(item.status),key=f"status_{item.id}")
                if status!=item.status and st.button("Update",key=f"update_{item.id}"):
                    with open_session() as db: update_appointment_status(db,tenant_id,item.id,status)
                    st.rerun()
    else:
        st.subheader("Workspace settings"); st.write(f"**Workspace:** {workspace}"); st.write(f"**Account:** {full_name} · {email}")
        st.info("This MVP supports separate workspaces/accounts. Team invitations, email verification, and password reset are not implemented. gTTS sends text to Google's TTS service; use only with non-sensitive content.")
if __name__=="__main__": main()
