from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from voice_receptionist.db.base import Base
from voice_receptionist.db import models  # noqa: F401
from voice_receptionist.db.models import Tenant,Document,DocumentChunk
from voice_receptionist.services.retrieval import retrieve_chunks
def test_retrieval_never_returns_another_tenants_chunks():
    engine=create_engine("sqlite:///:memory:"); Base.metadata.create_all(engine); Session=sessionmaker(engine)
    with Session() as db:
        a,b=Tenant(name="A"),Tenant(name="B"); db.add_all([a,b]); db.flush()
        da,dbb=Document(tenant_id=a.id,filename="a.txt"),Document(tenant_id=b.id,filename="b.txt"); db.add_all([da,dbb]); db.flush()
        db.add_all([DocumentChunk(tenant_id=a.id,document_id=da.id,chunk_index=0,content="secret alpha opening hours"),DocumentChunk(tenant_id=b.id,document_id=dbb.id,chunk_index=0,content="secret beta opening hours")]); db.commit()
        results=retrieve_chunks(db,a.id,"alpha opening hours")
        assert results and all("alpha" in row["content"] for row in results)
