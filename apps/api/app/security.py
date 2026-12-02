"""Passwords, tokens and private-data encryption."""

import base64
import hashlib
import hmac
import re
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import SecretStr

from app.config import Settings

ACCESS_MINUTES = 15
_hasher = PasswordHasher()
# Checked when the user is unknown, so both answers take the same time.
_DUMMY = _hasher.hash(secrets.token_hex(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def check_password(saved: str | None, password: str) -> bool:
    try:
        return _hasher.verify(saved or _DUMMY, password) and saved is not None
    except (Argon2Error, InvalidHashError):
        return False


def clean_mobile(text: str) -> str | None:
    """Indian mobile numbers only: returns +91 and 10 digits."""
    digits = re.sub(r"[\s-]", "", text)
    match = re.fullmatch(r"(?:\+?91|0)?([6-9]\d{9})", digits, flags=re.ASCII)
    return f"+91{match.group(1)}" if match else None


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def _key(value: SecretStr | None, name: str) -> bytes:
    raw = value.get_secret_value() if value else ""
    if not re.fullmatch(r"[0-9a-f]{64}", raw):
        raise ValueError(f"{name} must be 64 hex letters")
    return bytes.fromhex(raw)


class Vault:
    """Holds the secret keys."""

    def __init__(self, settings: Settings) -> None:
        self._pii = AESGCM(_key(settings.pii_key, "JNN_PII_KEY"))
        self._hash = _key(settings.hash_key, "JNN_HASH_KEY")
        self._jwt = _key(settings.jwt_key, "JNN_JWT_KEY")
        self._link = _key(settings.link_key, "JNN_LINK_KEY")

    def encrypt(self, text: str) -> bytes:
        nonce = secrets.token_bytes(12)
        return nonce + self._pii.encrypt(nonce, text.encode(), b"mobile-v1")

    def decrypt(self, data: bytes) -> str:
        return self._pii.decrypt(data[:12], data[12:], b"mobile-v1").decode()

    def keyed_hash(self, kind: str, value: str) -> bytes:
        return hmac.new(self._hash, f"{kind}:{value}".encode(), hashlib.sha256).digest()

    def link_token(self, nonce: str) -> str:
        """The citizen's link. It is never saved; it can be made again from the nonce."""
        raw = hmac.new(self._link, nonce.encode(), hashlib.sha256).digest()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    def access_token(self, user_id: UUID) -> str:
        now = datetime.now(UTC)
        claims = {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=ACCESS_MINUTES),
            "iss": "jnn",
            "aud": "jnn-staff",
        }
        return jwt.encode(claims, self._jwt, algorithm="HS256")

    def read_access_token(self, token: str) -> UUID | None:
        try:
            claims = jwt.decode(
                token,
                self._jwt,
                algorithms=["HS256"],
                issuer="jnn",
                audience="jnn-staff",
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
            return UUID(claims["sub"])
        except (jwt.PyJWTError, ValueError):
            return None
