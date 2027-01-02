import secrets
from voice_receptionist.contracts.cards import UICardEvent


class CardEmitter:
    """Cards derive only from backend tool outputs and trusted vault display values."""

    def emit(self, card_type, title, fields=None, actions=None):
        return UICardEvent(card_type=card_type, title=title, card_id=secrets.token_hex(8),
                           fields=fields or {}, actions=actions or {}).model_dump()

    def from_tool(self, tool_name, result, display):
        mapping = {"find_doctors": ("doctor_list", "Doctors"),
                   "list_my_appointments": ("appointments", "Your appointments"),
                   "book_appointment": ("booking_confirmation", "Appointment confirmed"),
                   "hospital_faq": ("faq_citations", "Hospital information")}
        kind, title = mapping.get(tool_name, ("booking_form", "Continue"))
        return self.emit(kind, title, display, [])
