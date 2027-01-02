from pydantic import BaseModel


class CleanupResult(BaseModel):
    session_id: str
    purged: bool
    removed_handles: int = 0
