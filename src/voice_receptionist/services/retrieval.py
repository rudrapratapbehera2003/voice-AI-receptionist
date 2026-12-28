"""Hospital FAQ retrieval compatibility exports."""
from voice_receptionist.services.rag import retrieve_hospital_evidence,grounded_prompt

retrieve_chunks=retrieve_hospital_evidence
__all__=["retrieve_hospital_evidence","retrieve_chunks","grounded_prompt"]
