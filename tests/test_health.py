from voice_receptionist.core.config import Settings
from voice_receptionist.core.health import get_health_status


def test_health_status_uses_application_settings():
    settings = Settings(name="Test Nimis", env="test")
    assert get_health_status(settings) == {"status": "ok", "application": "Test Nimis", "environment": "test"}
