from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from voice_receptionist.db.base import Base
from voice_receptionist.db import models  # noqa
from voice_receptionist.db.models import User,ChatThread,ChatMessage
from voice_receptionist.services.security import hash_password
from voice_receptionist.services.chat import load_thread_messages,delete_thread

def test_patient_cannot_read_or_delete_another_patients_chat():
    engine=create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session=sessionmaker(engine)
    with Session() as db:
        a=User(full_name="Patient A",email="a@example.com",phone="+911111111111",password_hash=hash_password("password-A-123"))
        b=User(full_name="Patient B",email="b@example.com",phone="+922222222222",password_hash=hash_password("password-B-123"))
        db.add_all([a,b]); db.flush()
        thread=ChatThread(user_id=a.id,title="Private chat"); db.add(thread); db.flush()
        db.add(ChatMessage(thread_id=thread.id,role="assistant",content="private")); db.commit()
        try:
            load_thread_messages(db,b.id,thread.id)
            assert False,"cross-patient read should be rejected"
        except ValueError: pass
        assert delete_thread(db,b.id,thread.id) is False
        assert load_thread_messages(db,a.id,thread.id)[0].content=="private"
