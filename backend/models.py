import json
import secrets
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from backend.time_utils import now_lima

db = SQLAlchemy()


def mask_sensitive(value: str, visible_tail: int = 4) -> str:
    """Mask PII strings (e.g. DNI/passport/phone) preserving only the trailing characters."""
    if not value:
        return ""
    clean = str(value).strip()
    if len(clean) <= visible_tail:
        return "*" * len(clean)
    return "*" * (len(clean) - visible_tail) + clean[-visible_tail:]


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=True)
    document_type = db.Column(db.String(20), default="DNI")
    document_number = db.Column(db.String(30), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default="cliente")  # 'cliente', 'operador', 'admin'
    is_active = db.Column(db.Boolean, default=True)

    # Email OTP Verification & 2FA Security
    is_verified = db.Column(db.Boolean, default=False)
    verification_code_hash = db.Column(db.String(128), nullable=True)
    verification_code_expires_at = db.Column(db.DateTime, nullable=True)
    otp_attempts = db.Column(db.Integer, default=0)
    last_otp_sent_at = db.Column(db.DateTime, nullable=True)
    two_factor_enabled = db.Column(db.Boolean, default=False)
    avatar_url = db.Column(db.Text, nullable=True)
    theme_preference = db.Column(db.String(20), default="light")

    # Brute-Force Lockout & Login Audit
    failed_login_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    last_login_ip = db.Column(db.String(64), nullable=True)
    last_login_at = db.Column(db.DateTime, nullable=True)

    # Password Reset Token (HMAC-SHA256 hashed, single-use, 15 min)
    reset_token_hash = db.Column(db.String(128), nullable=True, index=True)
    reset_token_expires_at = db.Column(db.DateTime, nullable=True)
    last_reset_sent_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=now_lima)
    updated_at = db.Column(db.DateTime, default=now_lima, onupdate=now_lima)

    bookings = db.relationship("Booking", backref="user", lazy=True)
    sessions = db.relationship("UserSession", backref="user", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256:600000")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self, include_sensitive: bool = False):
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone if include_sensitive else mask_sensitive(self.phone or "", 4),
            "document_type": self.document_type,
            "document_number": (self.document_number or "") if include_sensitive else mask_sensitive(self.document_number or "", 3),
            "role": self.role,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "two_factor_enabled": bool(self.two_factor_enabled or self.role in ("admin", "operador")),
            "avatar_url": self.avatar_url or "",
            "theme_preference": self.theme_preference or "light",
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        return data


class UserSession(db.Model):
    __tablename__ = "user_sessions"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False, default="cliente")
    ip_address = db.Column(db.String(64), nullable=True)
    user_agent_hash = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=now_lima)
    last_activity_at = db.Column(db.DateTime, default=now_lima, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_revoked = db.Column(db.Boolean, default=False, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "jti": self.jti,
            "role": self.role,
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_revoked": self.is_revoked,
        }


class SecurityAuditLog(db.Model):
    __tablename__ = "security_audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    email = db.Column(db.String(120), nullable=True, index=True)
    event_type = db.Column(db.String(60), nullable=False, index=True)
    ip_address = db.Column(db.String(64), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    details = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime, default=now_lima, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "event_type": self.event_type,
            "ip_address": self.ip_address or "",
            "details": self.details or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TourPackage(db.Model):
    __tablename__ = "tour_packages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False)  # aventura, naturaleza, cultura
    duration = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)  # Base price in Soles (PEN S/.)
    description = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(300), nullable=False)
    highlights = db.Column(db.Text, nullable=True)  # JSON string list
    includes = db.Column(db.Text, nullable=True)    # JSON string list
    itinerary = db.Column(db.Text, nullable=True)
    max_capacity = db.Column(db.Integer, default=20)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=now_lima)

    bookings = db.relationship("Booking", backref="package", lazy=True)

    def to_dict(self, target_currency="PEN", rate=1.0, symbol="S/."):
        hl = []
        inc = []
        if self.highlights:
            try:
                hl = json.loads(self.highlights)
            except Exception:
                hl = [self.highlights]
        if self.includes:
            try:
                inc = json.loads(self.includes)
            except Exception:
                inc = [self.includes]

        from backend.services.currency_service import CurrencyService
        converted_price = CurrencyService.ceil_amount(self.price * rate)

        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "category": self.category,
            "duration": self.duration,
            "price_pen": self.price,
            "price": converted_price,
            "currency": target_currency,
            "currency_symbol": symbol,
            "price_formatted": f"{symbol} {converted_price:.2f}",
            "description": self.description,
            "image_url": self.image_url,
            "highlights": hl,
            "includes": inc,
            "itinerary": self.itinerary or "",
            "max_capacity": self.max_capacity,
            "is_active": self.is_active
        }


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    package_id = db.Column(db.Integer, db.ForeignKey("tour_packages.id"), nullable=False)
    booking_date = db.Column(db.Date, nullable=False)
    travelers = db.Column(db.Integer, nullable=False, default=1)

    # Financials (Base PEN + Currency selected by customer)
    unit_price = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)
    tax_amount = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)  # in PEN

    currency = db.Column(db.String(10), default="PEN")   # PEN, USD, EUR
    currency_rate = db.Column(db.Float, default=1.0)
    total_currency = db.Column(db.Float, nullable=True)  # in chosen currency

    # Passenger info
    titular_name = db.Column(db.String(120), nullable=False)
    titular_doc = db.Column(db.String(30), nullable=False)
    titular_phone = db.Column(db.String(30), nullable=False)
    titular_email = db.Column(db.String(120), nullable=False)
    hotel_pickup = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    # Status: 'pendiente', 'confirmada', 'completada', 'cancelada'
    status = db.Column(db.String(30), default="pendiente", nullable=False)
    created_at = db.Column(db.DateTime, default=now_lima)
    updated_at = db.Column(db.DateTime, default=now_lima, onupdate=now_lima)

    payments = db.relationship("Payment", backref="booking", lazy=True, cascade="all, delete-orphan")

    @classmethod
    def generate_reference(cls):
        """Generate high-entropy unambiguous booking reference (prevents IDOR enumeration)."""
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        suffix = "".join(secrets.choice(alphabet) for _ in range(8))
        return f"BGN-{suffix}"

    def to_dict(self, include_pii: bool = True):
        sym = "S/." if self.currency == "PEN" else ("$" if self.currency == "USD" else "€")
        final_amt = self.total_currency if self.total_currency else self.total_amount
        return {
            "id": self.id,
            "reference_code": self.reference_code,
            "user_id": self.user_id,
            "package_id": self.package_id,
            "package_name": self.package.name if self.package else "Tour Buganvilla",
            "package": self.package.to_dict() if self.package else None,
            "booking_date": self.booking_date.strftime("%Y-%m-%d") if self.booking_date else None,
            "travelers": self.travelers,
            "unit_price": self.unit_price,
            "subtotal": self.subtotal,
            "tax_amount": self.tax_amount,
            "total_amount_pen": self.total_amount,
            "currency": self.currency,
            "currency_rate": self.currency_rate,
            "total_amount": final_amt,
            "total_formatted": f"{sym} {final_amt:.2f}",
            "titular_name": self.titular_name if include_pii else mask_sensitive(self.titular_name, 2),
            "titular_doc": self.titular_doc if include_pii else mask_sensitive(self.titular_doc, 3),
            "titular_phone": self.titular_phone if include_pii else mask_sensitive(self.titular_phone, 3),
            "titular_email": self.titular_email if include_pii else mask_sensitive(self.titular_email, 8),
            "hotel_pickup": (self.hotel_pickup or "") if include_pii else "",
            "notes": (self.notes or "") if include_pii else "",
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "payments": [p.to_dict() for p in self.payments]
        }


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable=False)
    method = db.Column(db.String(30), nullable=False)  # 'yape', 'plin', 'tarjeta', 'paypal', 'transferencia'
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default="PEN")
    transaction_code = db.Column(db.String(50), nullable=True)
    approval_code = db.Column(db.String(50), nullable=True)
    card_last4 = db.Column(db.String(4), nullable=True)
    status = db.Column(db.String(30), default="completado")  # 'completado', 'fallido', 'pendiente'
    gateway_response = db.Column(db.Text, nullable=True)     # JSON response
    created_at = db.Column(db.DateTime, default=now_lima)

    def to_dict(self):
        sym = "S/." if self.currency == "PEN" else ("$" if self.currency == "USD" else "€")
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "method": self.method,
            "amount": self.amount,
            "currency": self.currency,
            "amount_formatted": f"{sym} {self.amount:.2f}",
            "transaction_code": self.transaction_code,
            "approval_code": self.approval_code,
            "card_last4": self.card_last4,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    tour_interest = db.Column(db.String(150), nullable=True)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="nuevo")
    created_at = db.Column(db.DateTime, default=now_lima)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone or "",
            "tour_interest": self.tour_interest or "",
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class SiteConfig(db.Model):
    __tablename__ = "site_config"

    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, nullable=False, default="")
    updated_at = db.Column(db.DateTime, default=now_lima, onupdate=now_lima)

    def to_dict(self):
        return {
            "key": self.key,
            "value": self.value,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Destination(db.Model):
    __tablename__ = "destinations"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    tag = db.Column(db.String(100), nullable=False, default="Ica · Perú")
    description = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(350), nullable=False)
    filter_key = db.Column(db.String(50), nullable=False, default="all")
    is_active = db.Column(db.Boolean, default=True)
    display_order = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=now_lima)

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "tag": self.tag,
            "description": self.description,
            "image_url": self.image_url,
            "filter_key": self.filter_key,
            "is_active": bool(self.is_active),
            "display_order": self.display_order or 1,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
