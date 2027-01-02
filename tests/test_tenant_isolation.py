def test_persistent_chat_models_are_not_part_of_domain_schema():
    from voice_receptionist.db import models
    assert not hasattr(models, "ChatThread")
    assert not hasattr(models, "ChatMessage")
