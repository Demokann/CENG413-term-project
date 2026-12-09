"""Password hashing and the signed session cookie. No DB access here (see app/web.py)."""

import base64
import hmac
import json
import os
import time
from hashlib import sha256

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Request, Response

SESSION_SECRET = os.environ.get("SESSION_SECRET", "")
if not SESSION_SECRET:
    raise RuntimeError(
        "SESSION_SECRET environment variable is required (a long random value; "
        "sessions are signed with it)."
    )

COOKIE_NAME = "tb_session"
COOKIE_MAX_AGE = 8 * 60 * 60  # 8 hours

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:  # malformed hash, wrong algorithm, etc.
        return False


def _sign(payload: bytes) -> str:
    return hmac.new(SESSION_SECRET.encode(), payload, sha256).hexdigest()


def _encode_cookie(user_id: int) -> str:
    payload = json.dumps({"uid": user_id, "exp": int(time.time()) + COOKIE_MAX_AGE}).encode()
    body = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    return f"{body}.{_sign(payload)}"


def _decode_cookie(value: str) -> int | None:
    try:
        body, signature = value.split(".", 1)
        payload = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        if not hmac.compare_digest(signature, _sign(payload)):
            return None
        data = json.loads(payload)
        if data["exp"] < time.time():
            return None
        return int(data["uid"])
    except Exception:
        return None


def set_session_cookie(response: Response, request: Request, user_id: int) -> None:
    response.set_cookie(
        COOKIE_NAME,
        _encode_cookie(user_id),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, samesite="lax")


def user_id_from_request(request: Request) -> int | None:
    value = request.cookies.get(COOKIE_NAME)
    return _decode_cookie(value) if value else None
