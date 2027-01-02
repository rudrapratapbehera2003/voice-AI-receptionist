from enum import Enum
from pydantic import BaseModel


class BreakerState(str, Enum): CLOSED = "CLOSED"; OPEN = "OPEN"; HALF_OPEN = "HALF_OPEN"


class BreakerSnapshot(BaseModel):
    name: str
    state: BreakerState
    failures: int
    retry_after: float | None = None
