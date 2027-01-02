from dataclasses import dataclass


@dataclass(frozen=True)
class ReceptionistSession:
    session_id: str
    user_id: int
    role: str = "patient"

    def assert_owner(self, session_id: str):
        if session_id != self.session_id: raise PermissionError("Session scope mismatch.")
