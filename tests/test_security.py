from voice_receptionist.services.security import hash_password, verify_password


def test_password_hash_is_salted_and_verifiable():
    first = hash_password("a-strong-password")
    second = hash_password("a-strong-password")
    assert first != second and verify_password("a-strong-password", first)
    assert not verify_password("wrong-password", first)
