import datetime
import time

from app.core.auth import (
    create_access_token,
    decode_access_token,
    generate_invitation_token,
    hash_password,
    verify_password,
)
from app.core.security import hash_secret_token, verify_secret_token


def test_password_hashing_and_verification():
    password = "SuperSecretPassword123!"
    hashed = hash_password(password)

    assert hashed.startswith("pbkdf2:sha256:100000$")
    assert hashed != password

    # Correct password succeeds
    assert verify_password(password, hashed) is True

    # Incorrect password fails
    assert verify_password("WrongPassword!", hashed) is False
    assert verify_password("", hashed) is False

    # Malformed hash fails safely
    assert verify_password(password, "invalid_hash_string") is False
    assert verify_password(password, "pbkdf2:sha256$bad") is False


def test_access_token_creation_and_decoding():
    user_id = "user-1234-uuid"
    email = "test@example.com"

    token = create_access_token(user_id=user_id, email=email)
    assert isinstance(token, str)
    assert len(token.split(".")) == 3

    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == user_id
    assert payload["email"] == email
    assert "exp" in payload
    assert "iat" in payload
    assert "jti" in payload


def test_access_token_tampering_rejected():
    token = create_access_token(user_id="user-1", email="user1@example.com")
    parts = token.split(".")

    # Tamper with payload
    tampered_token = f"{parts[0]}.eyJhZG1pbiI6dHJ1ZX0.{parts[2]}"
    assert decode_access_token(tampered_token) is None

    # Tamper with signature
    tampered_sig_token = f"{parts[0]}.{parts[1]}.badsignature"
    assert decode_access_token(tampered_sig_token) is None

    # Truncated tokens
    assert decode_access_token("abc.xyz") is None
    assert decode_access_token("") is None


def test_access_token_expiration():
    # Token with 1 second validity
    token = create_access_token(
        user_id="user-exp",
        email="exp@example.com",
        expires_delta=datetime.timedelta(seconds=1),
    )
    assert decode_access_token(token) is not None

    # Wait for expiration
    time.sleep(1.2)
    assert decode_access_token(token) is None


def test_invitation_token_generation_and_hashing():
    raw_token, token_hash = generate_invitation_token()

    assert raw_token.startswith("cnry_inv_")
    assert len(raw_token) > 40
    assert len(token_hash) == 64  # SHA-256 hex string

    # Raw token never equals hash
    assert raw_token != token_hash

    # Hash is deterministic
    assert hash_secret_token(raw_token) == token_hash
    assert verify_secret_token(raw_token, token_hash) is True

    # Bad token fails verification
    assert verify_secret_token("cnry_inv_fake_token", token_hash) is False
