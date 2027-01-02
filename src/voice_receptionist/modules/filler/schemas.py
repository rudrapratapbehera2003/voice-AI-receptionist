from pydantic import BaseModel


class FillerConfig(BaseModel):
    threshold_ms: int = 650
    phrase: str = "Let me check that for you."
