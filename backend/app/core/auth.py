import base64
import datetime
import hashlib
import hmac
import json
import secrets
from typing import Any, Dict, Optional, Tuple

from app.core.config import settings
from app.core.security import hash_secret_token


def hash_password(password: str) -> str:
    """
    Hashes a password using PBKDF2-HMAC-SHA256 with a cryptographically secure random salt.
    Format: pbkdf2:sha256:100000$salt_hex$hash_hex
    """
    salt = secrets.token_bytes(16)
    iterations = 100_000
    hash_bytes = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2:sha256:{iterations}${salt.hex()}${hash_bytes.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain password against a PBKDF2-HMAC-SHA256 hash using constant-time comparison.
    """
    try:
        parts = hashed_password.split("$")
        if len(parts) != 3:
            return False
        algo_iter, salt_hex, expected_hash_hex = parts
        _algorithm, iterations_str = algo_iter.split(":")[-2], algo_iter.split(":")[-1]
        iterations = int(iterations_str)
        salt = bytes.fromhex(salt_hex)
        hash_bytes = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
        return secrets.compare_digest(hash_bytes.hex(), expected_hash_hex)
    except Exception:
        return False


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64decode(data_str: str) -> bytes:
    # Add padding if needed
    remainder = len(data_str) % 4
    if remainder > 0:
        data_str += "=" * (4 - remainder)
    return base64.urlsafe_b64decode(data_str)


def create_access_token(
    user_id: str,
    email: str,
    expires_delta: Optional[datetime.timedelta] = None,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Creates a signed HMAC-SHA256 JWT-like bearer token with expiration.
    """
    header = {"alg": "HS256", "typ": "JWT"}
    now = datetime.datetime.now(datetime.timezone.utc)
    if expires_delta is None:
        expires_delta = datetime.timedelta(hours=24)
    exp = now + expires_delta

    payload: Dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "iat": now.timestamp(),
        "exp": exp.timestamp(),
        "jti": secrets.token_hex(16),
    }
    if extra_claims:
        payload.update(extra_claims)

    encoded_header = _b64encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    encoded_payload = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{encoded_header}.{encoded_payload}"

    signature = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        signing_input.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    encoded_signature = _b64encode(signature)

    return f"{signing_input}.{encoded_signature}"


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Validates signature and expiration of an access token.
    Returns payload dictionary if valid, or None if invalid or expired.
    """
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            return None
        encoded_header, encoded_payload, encoded_signature = parts

        signing_input = f"{encoded_header}.{encoded_payload}"
        expected_sig = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            signing_input.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64decode(encoded_signature)

        if not secrets.compare_digest(expected_sig, provided_sig):
            return None

        payload_bytes = _b64decode(encoded_payload)
        payload = json.loads(payload_bytes.decode("utf-8"))

        now_ts = datetime.datetime.now(datetime.timezone.utc).timestamp()
        if payload.get("exp", 0) <= now_ts:
            return None

        return payload
    except Exception:
        return None


def generate_invitation_token() -> Tuple[str, str]:
    """
    Generates a secure random invitation token with at least 256 bits of entropy.
    Returns:
        (raw_token, token_hash):
        - raw_token: sent to invitee in acceptance link.
        - token_hash: SHA-256 digest persisted in organization_invitations.
    """
    raw_token = "cnry_inv_" + secrets.token_urlsafe(32)
    token_hash = hash_secret_token(raw_token)
    return raw_token, token_hash
