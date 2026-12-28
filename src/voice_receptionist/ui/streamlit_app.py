"""Nimis Medical Voice Receptionist UI."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"src"))
import streamlit as st
from datetime import date,time
from sqlalchemy import select
from voice_receptionist.db.session import init_db,open_session
from voice_receptionist.db.models import User,ChatThread,ChatMessage
from voice_receptionist.services.auth import register_patient,authenticate_user,refresh_principal,is_admin
from voice_receptionist.services.medical_sql import list_departments,find_doctors,available_slots,create_booking,patient_appointments,admin_appointments,patient_summaries
from voice_receptionist.services.chat import process_chat,list_threads,load_thread_messages,delete_thread
from voice_receptionist.services.voice import transcribe_audio,synthesize_speech
from voice_receptionist.services.pdf_ingestion import ingest_pdf_bytes_admin
st.set_page_config(page_title="Nimis Medical Receptionist",page_icon="✚",layout="wide")
init_db()
for k,v in {"user_id":None,"thread_id":None,"new_chat":False,"booking":False,"booking_step":1,"booking_name":"","booking_phone":"","booking_department":"","doctor_id":None,"audio_cache":{},"played_audio_ids":set(),"muted":False,"autoplay":False,"draft":""}.items():
    if k not in st.session_state: st.session_state[k]=v

def auth():
    st.title("✚ Nimis Medical Receptionist")
    st.write("Your hospital front desk assistant for appointments, doctor discovery, hospital FAQs and visit history.")
    a,b=st.tabs(["Sign in","Patient signup"])
    with a:
        with st.form("login"):
            email=st.text_input("Email"); password=st.text_input("Password",type="password")
            submit=st.form_submit_button("Sign in")
        if submit:
            with open_session() as db: u=authenticate_user(db,email,password)
            if u: st.session_state.user_id=u.id; st.rerun()
            st.error("Invalid email or password.")
    with b:
        with st.form("signup"):
            name=st.text_input("Full name"); phone=st.text_input("Mobile number"); email=st.text_input("Email")
            password=st.text_input("Password (10+ characters)",type="password")
            submit=st.form_submit_button("Create patient account")
        if submit:
            try:
                with open_session() as db: u=register_patient(db,name,email,phone,password)
                st.session_state.user_id=u.id; st.rerun()
            except ValueError as e: st.error(str(e))

def show_appointment(a):
    with st.container(border=True):
        st.markdown("**"+str(a.get("confirmation_code",""))+" · "+str(a.get("status","")).title()+"**")
        st.write(str(a.get("visit_date"))+" "+str(a.get("slot_time"))+" · "+str(a.get("doctor","")))
        st.caption(str(a.get("department",""))+" · "+str(a.get("patient_name",""))+" · "+str(a.get("patient_phone","")))

def card(c,u,admin,msg_id):
    if not c: return
    kind=c.get("type")
    if kind=="booking_prompt":
        with st.container(border=True):
            st.write("I can guide you through booking a visit.")
            if st.button("Book Appointment",key="booking_prompt_"+str(msg_id)):
                st.session_state.booking=True; st.session_state.booking_step=1; st.session_state.doctor_id=None; st.rerun()
    if kind=="doctor_cards":
        for d in c.get("items",[]):
            with st.container(border=True):
                st.markdown("**"+d["full_name"]+" · "+d["department"]+"**")
                st.caption(d["specialization"]+" · "+d["qualification"]+" · ₹"+str(d["consultation_fee"]))
                if st.button("Book with this Doctor",key="book_doc_"+str(msg_id)+"_"+str(d["id"])):
                    st.session_state.booking=True; st.session_state.booking_step=1; st.session_state.doctor_id=d["id"]; st.rerun()
    if kind=="confirmation": show_appointment(c.get("appointment",{}))
    if kind=="appointments":
        for label,items in c.get("groups",{}).items():
            st.markdown("**"+label+"**")
            for a in items: show_appointment(a)
            if not items: st.caption("No appointments.")
    if kind=="admin_appointments":
        for a in c.get("items",[]): show_appointment(a)
    if kind=="departments":
        for d in c.get("items",[]): st.write(d["name"]+" — "+str(d.get("description") or ""))
    if kind=="medical_summaries":
        for s in c.get("items",[]): st.write(s["summary_text"])
        if not c.get("items"): st.info("No summaries on your account.")

def booking(u):
    st.subheader("Guided appointment booking")
    step=st.session_state.booking_step
    st.caption("Step "+str(step)+" of 3")
    if step==1:
        with st.form("booking_patient_details"):
            pname=st.text_input("Patient name",value=st.session_state.booking_name or u.full_name)
            phone=st.text_input("Mobile number",value=st.session_state.booking_phone or u.phone)
            go=st.form_submit_button("Continue")
        if go:
            if not pname.strip() or len(phone.strip())<8: st.error("Enter a patient name and valid mobile number.")
            else:
                st.session_state.booking_name=pname.strip(); st.session_state.booking_phone=phone.strip()
                st.session_state.booking_step=2; st.rerun()
    elif step==2:
        with open_session() as db: deps=list_departments(db); docs=find_doctors(db)
        if not deps or not docs: st.warning("Doctor directory is empty. Run python -m scripts.seed_database."); return
        names=[d["name"] for d in deps]
        preset=next((d for d in docs if d["id"]==st.session_state.doctor_id),None)
        initial=names.index(preset["department"]) if preset else 0
        with st.form("booking_doctor_details"):
            dept=st.selectbox("Department",names,index=initial)
            subset=[d for d in docs if d["department"]==dept]
            labels=[d["full_name"]+" — "+d["specialization"] for d in subset]
            default=next((i for i,d in enumerate(subset) if preset and d["id"]==preset["id"]),0)
            chosen=st.selectbox("Doctor",labels,index=default)
            go=st.form_submit_button("Continue")
        if go:
            selected=subset[labels.index(chosen)]
            st.session_state.booking_department=dept; st.session_state.doctor_id=selected["id"]
            st.session_state.booking_step=3; st.rerun()
    elif step==3:
        with open_session() as db:
            doctors=find_doctors(db)
        selected=next((d for d in doctors if d["id"]==st.session_state.doctor_id),None)
        if not selected:
            st.error("Please select a doctor again."); st.session_state.booking_step=2; return
        st.write("Patient: "+st.session_state.booking_name+" · "+st.session_state.booking_phone)
        st.write("Doctor: "+selected["full_name"]+" · "+selected["department"])
        with st.form("booking_date_time"):
            day=st.date_input("Preferred date",min_value=date.today())
            with open_session() as db: slots=available_slots(db,selected["id"],day)
            slot=st.selectbox("Available time",slots if slots else ["No slots available"])
            confirm=st.form_submit_button("Confirm appointment",disabled=not slots)
        if confirm:
            try:
                with open_session() as db:
                    result=create_booking(db,u.id,st.session_state.booking_name,st.session_state.booking_phone,
                                          selected["id"],day,time.fromisoformat(slot))
                confirmation={"confirmation_code":result["confirmation_code"],"status":result["status"],
                    "visit_date":str(result["visit_date"]),"slot_time":str(result["slot_time"]),
                    "doctor":selected["full_name"],"department":selected["department"],
                    "patient_name":result["patient_name"],"patient_phone":result["patient_phone"]}
                if st.session_state.thread_id is not None:
                    with open_session() as db:
                        owned=db.scalar(select(ChatThread.id).where(ChatThread.id==st.session_state.thread_id,ChatThread.user_id==u.id))
                        if owned:
                            db.add(ChatMessage(thread_id=owned,role="assistant",
                                content="Your Nimis appointment is confirmed. Confirmation code: "+result["confirmation_code"],
                                card_metadata={"type":"confirmation","appointment":confirmation}))
                            db.commit()
                st.session_state.booking=False; st.session_state.booking_step=1
                st.rerun()
            except ValueError as e: st.error(str(e))
    cols=st.columns(2)
    if step>1 and cols[0].button("Back"):
        st.session_state.booking_step-=1; st.rerun()
    if cols[1].button("Cancel booking"):
        st.session_state.booking=False; st.session_state.booking_step=1; st.rerun()

def chat(u,admin):
    st.markdown("## Welcome to Nimis, "+u.full_name.split()[0])
    st.write("I can help you book an appointment, find a doctor, check your appointments and answer hospital FAQs.")
    st.caption("Voice status: microphone input and spoken replies are available with the optional voice dependencies.")
    cols=st.columns(4)
    starters=[("Book appointment","How do I book an appointment?"),("Find a doctor","Show me the cardiologist"),("My appointments","Show my appointments"),("Hospital FAQs","What are the hospital visiting hours?")]
    for col,(label,q) in zip(cols,starters):
        if col.button(label): st.session_state.next_query=q
    with st.sidebar:
        st.subheader("My chats")
        with open_session() as db: threads=list_threads(db,u.id)
        if st.button("＋ New chat"): st.session_state.thread_id=None; st.session_state.new_chat=True; st.rerun()
        if threads and not st.session_state.new_chat:
            ids=[x.id for x in threads]
            if st.session_state.thread_id not in ids: st.session_state.thread_id=ids[0]
            chosen=st.selectbox("History",ids,index=ids.index(st.session_state.thread_id),format_func=lambda x:next((t.title for t in threads if t.id==x),str(x)))
            if chosen!=st.session_state.thread_id: st.session_state.thread_id=chosen; st.rerun()
            if st.button("Delete selected chat"):
                with open_session() as db: delete_thread(db,u.id,st.session_state.thread_id)
                st.session_state.thread_id=None; st.rerun()
    if st.session_state.thread_id:
        with open_session() as db: history=load_thread_messages(db,u.id,st.session_state.thread_id)
        for m in history:
            with st.chat_message(m.role):
                st.markdown(m.content)
                if m.role=="assistant":
                    card(m.card_metadata,u,admin,m.id)
                    if not st.session_state.muted:
                        try:
                            if m.id not in st.session_state.audio_cache: st.session_state.audio_cache[m.id]=synthesize_speech(m.content)
                            should_autoplay=st.session_state.autoplay and m.id not in st.session_state.played_audio_ids
                            st.audio(st.session_state.audio_cache[m.id],format="audio/mp3",autoplay=should_autoplay)
                            if should_autoplay: st.session_state.played_audio_ids.add(m.id)
                        except Exception as e: st.caption("Speech unavailable: "+str(e))
    if st.session_state.booking: booking(u)
    with st.expander("Voice controls"):
        st.session_state.muted=st.toggle("Mute spoken replies",value=st.session_state.muted)
        st.session_state.autoplay=st.toggle("Auto-play replies",value=st.session_state.autoplay)
    audio=st.audio_input("Speak to Nimis")
    if audio and st.button("Transcribe"):
        try: st.session_state.draft=transcribe_audio(audio.getvalue())
        except Exception as e: st.error("Transcription failed: "+str(e))
    if st.session_state.draft:
        st.info("Transcribed: "+st.session_state.draft)
        if st.button("Send transcription"): st.session_state.next_query=st.session_state.draft
    q=st.chat_input("Ask Nimis...")
    if st.session_state.get("next_query"): q=st.session_state.pop("next_query")
    if q:
        try:
            with open_session() as db: thread,reply,c=process_chat(db,u.id,st.session_state.thread_id,q)
            st.session_state.thread_id=thread.id; st.session_state.new_chat=False; st.session_state.draft=""; st.rerun()
        except Exception as e: st.error("Chat error: "+str(e))

def admin_panel(u):
    st.subheader("Admin dashboard")
    with st.form("admin_query"):
        day=st.date_input("Appointment date",value=date.today())
        go=st.form_submit_button("Load appointments")
    if go:
        with open_session() as db:
            if not is_admin(db,u.id): st.error("Admin role required."); return
            rows=admin_appointments(db,u.id,day)
        st.write(str(len(rows))+" appointments")
        for r in rows: show_appointment(r)
    with open_session() as db: allowed=is_admin(db,u.id)
    if not allowed: st.error("Admin role required."); return
    upload=st.file_uploader("Hospital FAQ / rules PDF",type=["pdf"])
    if upload and st.button("Ingest PDF"):
        try:
            with open_session() as db:
                doc=ingest_pdf_bytes_admin(db,u.id,upload.name,upload.getvalue())
            st.success("PDF ingested: "+doc.filename+" ("+str(doc.chunk_count)+" chunks).")
        except Exception as e: st.error("PDF ingestion failed: "+str(e))

def main():
    if st.session_state.user_id is None: auth(); return
    with open_session() as db:
        u=refresh_principal(db,st.session_state.user_id)
        if not u: st.session_state.user_id=None; st.rerun()
        admin=is_admin(db,u.id); u=db.scalar(select(User).where(User.id==u.id))
    with st.sidebar:
        st.title("✚ Nimis"); st.caption(u.full_name+" · "+u.role)
        page=st.radio("Menu",["Chat","My appointments","My medical summaries"]+(["Admin"] if admin else []))
        if st.button("Sign out"): st.session_state.user_id=None; st.session_state.thread_id=None; st.session_state.new_chat=False; st.rerun()
        with st.expander("Debug panel"):
            st.write({"user_id":u.id,"database_role":u.role,"admin_verified":admin,
                      "ollama_model":"llama3.2:1b","thread_id":st.session_state.thread_id,
                      "tts_cache_entries":len(st.session_state.audio_cache)})
            try:
                from sqlalchemy import text
                with open_session() as db: st.success("PostgreSQL connected" if db.execute(text("SELECT 1")).scalar()==1 else "Database check failed")
            except Exception as e: st.error("Database unavailable: "+str(e))
    if page=="Chat": chat(u,admin)
    elif page=="My appointments":
        with open_session() as db: groups=patient_appointments(db,u.id)
        for label,items in groups.items():
            st.subheader(label)
            for a in items: show_appointment(a)
            if not items: st.info("No appointments.")
    elif page=="My medical summaries":
        with open_session() as db: rows=patient_summaries(db,u.id)
        for s in rows: st.write(s["summary_text"])
        if not rows: st.info("No medical summaries.")
    elif page=="Admin": admin_panel(u)

if __name__=="__main__": main()
