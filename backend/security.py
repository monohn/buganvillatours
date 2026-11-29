import hashlib
import hmac
import re
import secrets
import threading
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from functools import wraps

import jwt
import requests
from flask import request, jsonify, g

from backend.config import Config
from backend.models import db, UserSession, SecurityAuditLog
from backend.time_utils import now_lima

_rate_lock = threading.Lock()
_ip_request_timestamps = defaultdict(list)


def get_client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return (request.remote_addr or "127.0.0.1")[:64]


def get_user_agent_hash() -> str:
    ua = request.headers.get("User-Agent", "")
    return hashlib.sha256(ua.encode("utf-8")).hexdigest()


def rate_limit(max_requests: int = 60, window_seconds: int = 60):
    """Thread-safe in-memory rate limiting decorator with periodic pruning."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            ip = get_client_ip()
            key = f"{request.endpoint}:{ip}"
            now = time.time()
            cutoff = now - window_seconds

            with _rate_lock:
                # Prune stale keys periodically to prevent memory exhaustion
                if len(_ip_request_timestamps) > 5000:
                    stale = [k for k, ts_list in _ip_request_timestamps.items() if not ts_list or ts_list[-1] <= cutoff]
                    for k in stale:
                        del _ip_request_timestamps[k]

                timestamps = [ts for ts in _ip_request_timestamps[key] if ts > cutoff]
                if len(timestamps) >= max_requests:
                    retry_after = int(max(1, window_seconds - (now - timestamps[0])))
                    resp = jsonify({
                        "success": False,
                        "error": "Demasiadas solicitudes. Por favor espere antes de reintentar.",
                        "retry_after": retry_after
                    })
                    resp.status_code = 429
                    resp.headers["Retry-After"] = str(retry_after)
                    return resp

                timestamps.append(now)
                _ip_request_timestamps[key] = timestamps

            return f(*args, **kwargs)
        return wrapper
    return decorator


def generate_verification_code() -> str:
    """Generates a cryptographically secure 6-digit numeric verification code."""
    return f"{secrets.randbelow(1000000):06d}"


def hash_otp_code(email: str, code: str) -> str:
    """Hash OTP with HMAC-SHA256 bound to email so DB compromises don't leak raw OTPs."""
    msg = f"{email.strip().lower()}:{code.strip()}".encode("utf-8")
    return hmac.new(Config.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def verify_otp_hash(email: str, code: str, expected_hash: str) -> bool:
    if not expected_hash or not code:
        return False
    candidate = hash_otp_code(email, code)
    return hmac.compare_digest(candidate, expected_hash)


def hash_reset_token(raw_token: str) -> str:
    """Hash password reset tokens with HMAC-SHA256 so raw tokens are never stored in DB."""
    return hmac.new(
        Config.SECRET_KEY.encode("utf-8"),
        (raw_token or "").strip().encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def create_credential_change_token(user_id: int, current_email: str, new_email: str = "", new_password_hash: str = "") -> str:
    """Short-lived signed token holding validated pending email/password change pending OTP confirmation."""
    now = datetime.utcnow()
    payload = {
        "sub": str(user_id),
        "user_id": user_id,
        "email": current_email,
        "new_email": new_email or "",
        "new_password_hash": new_password_hash or "",
        "purpose": "cred_change",
        "iat": now,
        "exp": now + timedelta(minutes=Config.OTP_EXPIRATION_MINUTES),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def generate_booking_access_token(reference_code: str, titular_email: str) -> str:
    """Generate a cryptographic HMAC token proving ownership of a guest booking."""
    msg = f"{reference_code.strip().upper()}:{titular_email.strip().lower()}".encode("utf-8")
    return hmac.new(Config.BOOKING_SIGNING_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def verify_booking_access_token(reference_code: str, titular_email: str, provided_token: str) -> bool:
    if not provided_token:
        return False
    expected = generate_booking_access_token(reference_code, titular_email)
    return hmac.compare_digest(expected, provided_token.strip())


def get_idle_timeout_minutes(role: str) -> int:
    return Config.ROLE_IDLE_TIMEOUT_MINUTES.get((role or "cliente").lower(), 10)


def create_access_token(user_id: int, email: str, name: str, role: str = "cliente") -> tuple[str, UserSession]:
    """
    Create a signed JWT backed by a persistent UserSession (supports role idle timeouts and revocation).
    Returns (jwt_token, user_session).
    """
    utc_now = datetime.utcnow()
    utc_exp = utc_now + timedelta(hours=Config.JWT_EXPIRATION_HOURS)
    lima_now = now_lima()
    lima_exp = lima_now + timedelta(hours=Config.JWT_EXPIRATION_HOURS)
    jti = str(uuid.uuid4())

    ip = None
    ua_hash = None
    try:
        ip = get_client_ip()
        ua_hash = get_user_agent_hash()
    except RuntimeError:
        pass

    session = UserSession(
        jti=jti,
        user_id=user_id,
        role=role,
        ip_address=ip,
        user_agent_hash=ua_hash,
        created_at=lima_now,
        last_activity_at=lima_now,
        expires_at=lima_exp,
        is_revoked=False
    )
    db.session.add(session)
    db.session.commit()

    payload = {
        "sub": str(user_id),
        "user_id": user_id,
        "email": email,
        "name": name,
        "role": role,
        "jti": jti,
        "iat": utc_now,
        "exp": utc_exp,
    }
    token = jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")
    return token, session


def create_2fa_challenge_token(user_id: int, email: str) -> str:
    """Short-lived signed challenge token (10 min) used strictly between password check and 2FA OTP."""
    now = datetime.utcnow()
    payload = {
        "sub": str(user_id),
        "user_id": user_id,
        "email": email,
        "purpose": "2fa_challenge",
        "iat": now,
        "exp": now + timedelta(minutes=Config.OTP_EXPIRATION_MINUTES),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    """Decode and verify JWT signature and expiration."""
    try:
        return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def _extract_token_from_request() -> tuple[str, bool]:
    """Return (token_str, came_from_cookie)."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip(), False

    cookie_token = request.cookies.get(Config.COOKIE_NAME, "")
    if cookie_token:
        return cookie_token.strip(), True

    return "", False


def _validate_csrf_if_cookie(from_cookie: bool) -> bool:
    """Enforce CSRF double-submit check when authenticating via HttpOnly cookie on unsafe methods."""
    if not from_cookie:
        return True
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return True
    cookie_csrf = request.cookies.get(Config.CSRF_COOKIE_NAME, "")
    header_csrf = request.headers.get("X-CSRF-Token", "")
    if not cookie_csrf or not header_csrf:
        return False
    return hmac.compare_digest(cookie_csrf, header_csrf)


def _validate_and_touch_session(payload: dict) -> tuple[bool, str, str]:
    """
    Validate session state and enforce role-based inactivity timeout.
    Returns (is_valid, error_message, error_code).
    """
    if not payload or payload.get("purpose") in ("2fa_challenge", "cred_change"):
        return False, "Token inválido para acceso directo.", "INVALID_TOKEN"

    jti = payload.get("jti")
    if not jti:
        return False, "Sesión sin identificador válido.", "INVALID_SESSION"

    session = UserSession.query.filter_by(jti=jti).first()
    if not session or session.is_revoked:
        return False, "Tu sesión ha sido cerrada o revocada. Inicia sesión nuevamente.", "SESSION_REVOKED"

    now = now_lima()
    if now > session.expires_at:
        session.is_revoked = True
        db.session.commit()
        return False, "Tu sesión ha expirado. Inicia sesión nuevamente.", "SESSION_EXPIRED"

    idle_limit_min = get_idle_timeout_minutes(session.role)
    if (now - session.last_activity_at) > timedelta(minutes=idle_limit_min):
        session.is_revoked = True
        db.session.commit()
        log_security_event(
            event_type="SESSION_IDLE_EXPIRED",
            user_id=session.user_id,
            email=payload.get("email"),
            details=f"Sesión expirada tras {idle_limit_min} min de inactividad (rol: {session.role})"
        )
        return False, f"Sesión cerrada automáticamente tras {idle_limit_min} minutos de inactividad.", "SESSION_IDLE_TIMEOUT"

    session.last_activity_at = now
    db.session.commit()
    g.current_session = session
    return True, "", ""


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token, from_cookie = _extract_token_from_request()
        if not token:
            return jsonify({
                "success": False,
                "error": "Acceso no autorizado. Debe iniciar sesión.",
                "code": "AUTH_REQUIRED"
            }), 401

        if not _validate_csrf_if_cookie(from_cookie):
            return jsonify({
                "success": False,
                "error": "Fallo de validación CSRF. Recargue la página e intente nuevamente.",
                "code": "CSRF_INVALID"
            }), 403

        payload = decode_access_token(token)
        if not payload:
            return jsonify({
                "success": False,
                "error": "Sesión inválida o expirada. Por favor inicie sesión nuevamente.",
                "code": "TOKEN_EXPIRED"
            }), 401

        valid, err_msg, err_code = _validate_and_touch_session(payload)
        if not valid:
            return jsonify({"success": False, "error": err_msg, "code": err_code}), 401

        g.current_user = payload
        return f(*args, **kwargs)
    return decorated


def token_optional(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        g.current_user = None
        g.current_session = None
        token, from_cookie = _extract_token_from_request()
        if token and _validate_csrf_if_cookie(from_cookie):
            payload = decode_access_token(token)
            if payload:
                valid, _, _ = _validate_and_touch_session(payload)
                if valid:
                    g.current_user = payload
        return f(*args, **kwargs)
    return decorated


def roles_required(*allowed_roles):
    """Decorator enforcing RBAC role authorization on top of active session."""
    def decorator(f):
        @wraps(f)
        @token_required
        def wrapper(*args, **kwargs):
            role = (g.current_user.get("role") or "").lower()
            if role not in [r.lower() for r in allowed_roles]:
                log_security_event(
                    event_type="UNAUTHORIZED_ROLE_ACCESS",
                    user_id=g.current_user.get("user_id"),
                    email=g.current_user.get("email"),
                    details=f"Rol '{role}' intentó acceder a {request.path}"
                )
                return jsonify({
                    "success": False,
                    "error": "No cuentas con permisos suficientes para esta operación."
                }), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator


def log_security_event(event_type: str, user_id: int = None, email: str = None, details: str = ""):
    """Persist security audit record without breaking the caller on logging failure."""
    try:
        ip = None
        ua = None
        try:
            ip = get_client_ip()
            ua = (request.headers.get("User-Agent", "") or "")[:255]
        except RuntimeError:
            pass

        entry = SecurityAuditLog(
            user_id=user_id,
            email=email.strip().lower() if email else None,
            event_type=event_type,
            ip_address=ip,
            user_agent=ua,
            details=(details or "")[:300]
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()


def validate_email(email: str) -> bool:
    if not email or len(email.strip()) > 120:
        return False
    pattern = r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate minimum production password complexity."""
    if not password or len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "La contraseña debe incluir al menos una letra y un número."
    return True, ""


def sanitize_text(value: str, max_length: int = 500) -> str:
    """Strip dangerous HTML/script payloads and normalize whitespace."""
    if not value:
        return ""
    cleaned = str(value)
    cleaned = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    return cleaned.strip()[:max_length]


def check_honeypot(data: dict) -> bool:
    """Return True if request looks human (honeypot empty), False if bot filled trap field."""
    trap = data.get("website_url") or data.get("company_website") or ""
    return not bool(str(trap).strip())


def verify_captcha_if_configured(data: dict) -> bool:
    """Verify Cloudflare Turnstile token server-side whenever TURNSTILE_SECRET_KEY is configured."""
    secret = Config.TURNSTILE_SECRET_KEY
    if not secret:
        return True
    token = (data.get("cf_turnstile_response") or data.get("captcha_token") or "").strip()
    if not token:
        return False
    try:
        resp = requests.post(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data={"secret": secret, "response": token, "remoteip": get_client_ip()},
            timeout=5,
        )
        result = resp.json()
        return bool(result.get("success"))
    except Exception:
        return False
