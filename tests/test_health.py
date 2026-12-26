from voice_receptionist.core.config import Settings
from voice_receptionist.core.health import get_health_status

def test_health_status_uses_application_settings() -> None:
    settings = Settings(name="Test Receptionist", env="test")
    assert get_health_status(settings) == {"status": "ok", "application": "Test Receptionist", "environment": "test"}
