import base64
import hashlib
import hmac
import os
import time
from collections import defaultdict, deque

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_NAME = "bankcrs_session"
SESSION_TTL_SECONDS = 8 * 60 * 60
_login_attempts = defaultdict(deque)


class LoginRequest(BaseModel):
    passcode: str


def _session_secret() -> bytes:
    secret = os.getenv("SESSION_SECRET", "")
    if not secret:
        raise HTTPException(status_code=503, detail="Demo auth is not configured")
    return secret.encode()


def _verify_passcode(candidate: str) -> bool:
    hashed = os.getenv("DEMO_PASSCODE_HASH", "")
    if hashed:
        try:
            scheme, iterations, salt_b64, digest_b64 = hashed.split("$", 3)
            if scheme != "pbkdf2_sha256":
                return False
            expected = base64.b64decode(digest_b64)
            actual = hashlib.pbkdf2_hmac(
                "sha256", candidate.encode(), base64.b64decode(salt_b64), int(iterations)
            )
            return hmac.compare_digest(actual, expected)
        except Exception:
            return False
    expected_passcode = os.getenv("DEMO_PASSCODE", "")
    if not expected_passcode:
        return False
    return hmac.compare_digest(
        hashlib.sha256(candidate.encode()).digest(),
        hashlib.sha256(expected_passcode.encode()).digest(),
    )


def _make_session() -> str:
    expiry = str(int(time.time()) + SESSION_TTL_SECONDS)
    signature = hmac.new(_session_secret(), expiry.encode(), hashlib.sha256).hexdigest()
    return expiry + "." + signature


def is_authenticated(request: Request) -> bool:
    cookie = request.cookies.get(COOKIE_NAME, "")
    if "." not in cookie:
        return False
    expiry, signature = cookie.rsplit(".", 1)
    try:
        if int(expiry) < int(time.time()):
            return False
    except ValueError:
        return False
    try:
        expected = hmac.new(_session_secret(), expiry.encode(), hashlib.sha256).hexdigest()
    except HTTPException:
        return False
    return hmac.compare_digest(signature, expected)


def _rate_limited(key: str, limit: int, window_seconds: int) -> bool:
    now = time.time()
    attempts = _login_attempts[key]
    while attempts and attempts[0] < now - window_seconds:
        attempts.popleft()
    if len(attempts) >= limit:
        return True
    attempts.append(now)
    return False


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response):
    client = request.client.host if request.client else "unknown"
    if _rate_limited("login:" + client, limit=5, window_seconds=300):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again later.")
    if not _verify_passcode(payload.passcode):
        raise HTTPException(status_code=401, detail="Incorrect passcode")
    response.set_cookie(
        COOKIE_NAME,
        _make_session(),
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )
    return {"authenticated": True}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"authenticated": False}


@router.get("/me")
def me(request: Request):
    return {"authenticated": is_authenticated(request)}
