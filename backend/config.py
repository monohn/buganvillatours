import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent

# Load .env file if present
load_dotenv(ROOT_DIR / ".env")


def _normalize_database_url(raw_url: str) -> str:
    """Normalize Render/Supabase postgres:// URLs for SQLAlchemy 2.0 and enforce SSL on Supabase."""
    url = (raw_url or "").strip()
    if not url:
        return f"sqlite:///{BASE_DIR / 'buganvilla.db'}"
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if "supabase." in url and "sslmode=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}sslmode=require"
    return url


class Config:
    PRODUCTION = os.environ.get("PRODUCTION", "false").lower() == "true"
    DEBUG = os.environ.get("FLASK_DEBUG", "false" if PRODUCTION else "true").lower() == "true"

    SECRET_KEY = os.environ.get("SECRET_KEY", "buganvilla-tours-secret-key-ica-2026-safe")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "jwt-buganvilla-peru-auth-secret-key-9988")
    BOOKING_SIGNING_KEY = os.environ.get("BOOKING_SIGNING_KEY", SECRET_KEY + "-booking-hmac")

    JWT_EXPIRATION_HOURS = int(os.environ.get("JWT_EXPIRATION_HOURS", 12))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 1 * 1024 * 1024))  # 1 MB max body

    # Role-based idle session timeouts (minutes)
    ROLE_IDLE_TIMEOUT_MINUTES = {
        "admin": int(os.environ.get("IDLE_TIMEOUT_ADMIN_MINUTES", 15)),
        "operador": int(os.environ.get("IDLE_TIMEOUT_OPERATOR_MINUTES", 15)),
        "cliente": int(os.environ.get("IDLE_TIMEOUT_CLIENT_MINUTES", 15)),
    }

    # Initial Admin Bootstrap Account (override via environment variables in production)
    ADMIN_NAME = os.environ.get("ADMIN_NAME", "Administrador Buganvilla")
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@buganvillatours.com.pe").strip().lower()
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin2026")

    # Verification & Brute-Force Protection
    OTP_EXPIRATION_MINUTES = int(os.environ.get("OTP_EXPIRATION_MINUTES", 10))
    OTP_MAX_ATTEMPTS = int(os.environ.get("OTP_MAX_ATTEMPTS", 5))
    OTP_RESEND_COOLDOWN_SECONDS = int(os.environ.get("OTP_RESEND_COOLDOWN_SECONDS", 60))
    MAX_LOGIN_ATTEMPTS = int(os.environ.get("MAX_LOGIN_ATTEMPTS", 5))
    ACCOUNT_LOCKOUT_MINUTES = int(os.environ.get("ACCOUNT_LOCKOUT_MINUTES", 15))
    REQUIRE_2FA_ADMIN = os.environ.get("REQUIRE_2FA_ADMIN", "true").lower() == "true"
    # Simulated 2FA for admin until a corporate inbox is connected (clients always use real email verification)
    ADMIN_SIMULATED_2FA = os.environ.get("ADMIN_SIMULATED_2FA", "true").lower() == "true"

    # Email Delivery Config (Resend, Brevo or SMTP)
    EMAIL_PROVIDER = os.environ.get("EMAIL_PROVIDER", "auto").lower()
    EMAIL_FROM = os.environ.get("EMAIL_FROM", "Buganvilla Tours <reservas@buganvillatours.com.pe>")
    RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
    BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "")
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")

    # Optional Anti-Bot Captcha (Cloudflare Turnstile)
    TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY", "")

    # Database Configuration (SQLite local -> Supabase PostgreSQL in production via DATABASE_URL)
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(os.environ.get("DATABASE_URL", ""))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # Session Cookie Flags
    COOKIE_NAME = "buganvilla_access_token"
    CSRF_COOKIE_NAME = "buganvilla_csrf_token"
    COOKIE_SECURE = PRODUCTION

    # Company Official Information
    COMPANY_NAME = "Buganvilla Tours E.I.R.L."
    COMPANY_RUC = "20534892019"
    COMPANY_ADDRESS = "Calle Camino Real D15, Residencial La Angostura, Ica, Perú"
    COMPANY_CITY = "Ica, Perú"
    COMPANY_EMAIL = "reservas@buganvillatours.com.pe"
    COMPANY_DIRCETUR = "DIRCETUR Ica Licencia Oficial Nº 042"

    # Telephony & WhatsApp
    WHATSAPP_NUMBER = "51956623396"
    WHATSAPP_DISPLAY = "+51 956 623 396"
    SECONDARY_WHATSAPP = "+51 948 401 267"
    LANDLINE_PHONE = "(056) 256581"

    # Payment details
    YAPE_NUMBER = "956 789 012"
    YAPE_HOLDER = "Buganvilla Tours E.I.R.L."
    BCP_ACCOUNT_SOLES = "215-98421039-0-28"
    BCP_CCI = "002-215-0098421039028-14"
    CURRENCY = "PEN"
    CURRENCY_SYMBOL = "S/."

    # CORS allowed origins (includes Render auto-URL when deployed)
    _raw_origins = os.environ.get("ALLOWED_ORIGINS", "")
    _render_url = os.environ.get("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    if _raw_origins.strip():
        CORS_ORIGINS = [o.strip().rstrip("/") for o in _raw_origins.split(",") if o.strip()]
        if _render_url and _render_url not in CORS_ORIGINS:
            CORS_ORIGINS.append(_render_url)
    elif PRODUCTION:
        CORS_ORIGINS = [u for u in [_render_url, "https://buganvillatours.com", "https://www.buganvillatours.com"] if u]
    else:
        CORS_ORIGINS = [
            "http://127.0.0.1:5000",
            "http://localhost:5000",
            "http://127.0.0.1:5050",
            "http://localhost:5050",
            "http://127.0.0.1:5500",
            "http://localhost:5500",
            "null",
        ]
