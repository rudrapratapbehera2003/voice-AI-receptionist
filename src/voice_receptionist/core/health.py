"""Process-level health information."""
from dataclasses import asdict, dataclass
from voice_receptionist.core.config import Settings


@dataclass(frozen=True)
class HealthStatus:
    status: str
    application: str
    environment: str


def get_health_status(settings: Settings) -> dict[str, str]:
    """Return process health; this does not imply DB or model availability."""
    return asdict(HealthStatus(status="ok", application=settings.name, environment=settings.env))
