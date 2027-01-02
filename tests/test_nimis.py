from datetime import date
import pytest
from pydantic import ValidationError
from voice_receptionist.modules.pii_redaction.service import PIIRedactor
from voice_receptionist.modules.token_vault.service import TokenVault
from voice_receptionist.modules.form_memory.service import FormMemory
from voice_receptionist.modules.tool_orchestration.schemas import ToolCall
from voice_receptionist.modules.hybrid_rag.service import reciprocal_rank_fusion, bm25_search
from voice_receptionist.contracts.forms import BookingForm


def test_pii_is_redacted_before_model_context():
    result = PIIRedactor().redact("Call me at +919876543210 or email nimis.user@example.com on 2027-01-02")
    assert "nimis.user@example.com" not in result.text and "+919876543210" not in result.text
    assert "2027-01-02" in result.text
    assert {"EMAIL", "PHONE"}.issubset(set(result.detected_types))


def test_vault_refs_are_session_scoped_and_purged():
    vault = TokenVault()
    ref = vault.put("session-a", "doctor", {"id": 17}, {"full_name": "Dr Demo"})
    assert vault.resolve("session-a", ref, "doctor")["id"] == 17
    with pytest.raises(KeyError): vault.resolve("session-b", ref)
    vault.purge("session-a")
    with pytest.raises(KeyError): vault.resolve("session-a", ref)


def test_form_memory_keeps_sensitive_values_in_vault():
    vault = TokenVault()
    memory = FormMemory()
    memory.remember_booking("s", {"patient_name": "Demo Patient", "patient_phone": "+919876543210",
                                  "slot_ref": "slot_ref_x"}, vault)
    hydrated = memory.hydrate("s", ["patient_name", "patient_phone", "slot_ref"], vault)
    assert hydrated["values"]["patient_name"] == "Demo Patient"
    assert hydrated["values"]["patient_phone"] == "+919876543210"


def test_tool_contract_rejects_unknown_fields_and_tools():
    with pytest.raises(ValidationError): ToolCall.model_validate(
        {"name": "book_appointment", "arguments": {}, "role": "admin"})
    with pytest.raises(ValidationError): ToolCall.model_validate({"name": "make_me_admin", "arguments": {}})


def test_booking_form_requires_opaque_slot_reference():
    with pytest.raises(ValidationError):
        BookingForm(patient_name="Patient", patient_phone="9876543210", slot_ref="42")


def test_rrf_merges_dense_and_bm25_results():
    dense = [{"id": "a", "text": "cardiology care", "metadata": {"filename": "f.pdf", "page": 1}},
             {"id": "b", "text": "other", "metadata": {"filename": "f.pdf", "page": 2}}]
    lexical = [{"id": "b", "text": "other", "metadata": {"filename": "f.pdf", "page": 2}},
               {"id": "a", "text": "cardiology care", "metadata": {"filename": "f.pdf", "page": 1}}]
    assert {x["id"] for x in reciprocal_rank_fusion(dense, lexical)} == {"a", "b"}
    assert bm25_search("cardiology", dense, 1)[0]["id"] == "a"
