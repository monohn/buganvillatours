from datetime import datetime, timedelta
from backend.config import Config
from backend.models import db, User, UserSession, SecurityAuditLog
from backend.security import (
    create_access_token,
    create_2fa_challenge_token,
    decode_access_token,
    generate_verification_code,
    get_client_ip,
    get_idle_timeout_minutes,
    hash_otp_code,
    log_security_event,
    sanitize_text,
    validate_email,
    validate_password_strength,
    verify_otp_hash,
)
from backend.services.email_service import EmailService


class AuthVerificationRequiredError(ValueError):
    """Raised when a user tries to log in before verifying their email address."""
    pass


class AccountLockedError(ValueError):
    """Raised when an account is temporarily locked due to brute-force attempts."""
    pass


class AuthService:
    @staticmethod
    def register(name: str, email: str, password: str, phone: str = "", document_number: str = "") -> dict:
        clean_name = sanitize_text(name, 120)
        if not clean_name or len(clean_name) < 2:
            raise ValueError("El nombre completo debe tener al menos 2 caracteres.")

        email = (email or "").strip().lower()
        if not validate_email(email):
            raise ValueError("El formato del correo electrónico no es válido.")

        ok_pwd, pwd_msg = validate_password_strength(password)
        if not ok_pwd:
            raise ValueError(pwd_msg)

        existing = User.query.filter_by(email=email).first()
        if existing:
            raise ValueError("Ya existe una cuenta registrada con este correo electrónico.")

        code = generate_verification_code()
        now = datetime.utcnow()
        expires_at = now + timedelta(minutes=Config.OTP_EXPIRATION_MINUTES)

        user = User(
            name=clean_name,
            email=email,
            phone=sanitize_text(phone, 30),
            document_number=sanitize_text(document_number, 30),
            role="cliente",
            is_active=True,
            is_verified=False,
            verification_code_hash=hash_otp_code(email, code),
            verification_code_expires_at=expires_at,
            otp_attempts=0,
            last_otp_sent_at=now,
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        EmailService.send_otp_email(email, clean_name, code, purpose="verify")
        log_security_event("REGISTER_OTP_SENT", user_id=user.id, email=email, details="Registro pendiente de verificación OTP")

        return {
            "user": user.to_dict(include_sensitive=False),
            "requires_verification": True,
            "message": f"Hemos enviado un código de 6 dígitos a {email}. Ingresa el código para activar tu cuenta."
        }

    @staticmethod
    def verify_code(email: str, code: str) -> dict:
        email = (email or "").strip().lower()
        code = (code or "").strip()

        user = User.query.filter_by(email=email).first()
        if not user:
            raise ValueError("Usuario no encontrado.")

        if user.is_verified:
            return {"user": user.to_dict(include_sensitive=True), "message": "Esta cuenta ya ha sido verificada previamente."}

        if not user.verification_code_hash:
            raise ValueError("No hay un código activo. Solicita un reenvío de código.")

        if user.verification_code_expires_at and datetime.utcnow() > user.verification_code_expires_at:
            user.verification_code_hash = None
            db.session.commit()
            raise ValueError("El código de verificación ha expirado. Solicita uno nuevo.")

        if user.otp_attempts >= Config.OTP_MAX_ATTEMPTS:
            user.verification_code_hash = None
            db.session.commit()
            log_security_event("OTP_MAX_ATTEMPTS", user_id=user.id, email=email, details="Código invalidado por exceso de intentos")
            raise ValueError("Demasiados intentos incorrectos. Solicita un nuevo código de verificación.")

        if not verify_otp_hash(email, code, user.verification_code_hash):
            user.otp_attempts = (user.otp_attempts or 0) + 1
            db.session.commit()
            log_security_event("OTP_FAILED", user_id=user.id, email=email, details=f"Intento fallido {user.otp_attempts}/{Config.OTP_MAX_ATTEMPTS}")
            remaining = max(0, Config.OTP_MAX_ATTEMPTS - user.otp_attempts)
            raise ValueError(f"El código ingresado es incorrecto. Te quedan {remaining} intento(s).")

        now = datetime.utcnow()
        user.is_verified = True
        user.verification_code_hash = None
        user.verification_code_expires_at = None
        user.otp_attempts = 0
        try:
            user.last_login_ip = get_client_ip()
        except RuntimeError:
            pass
        user.last_login_at = now
        db.session.commit()

        token, _ = create_access_token(user.id, user.email, user.name, user.role)
        idle_minutes = get_idle_timeout_minutes(user.role)
        log_security_event("OTP_VERIFIED", user_id=user.id, email=email, details="Cuenta verificada e inicio de sesión")

        return {
            "user": user.to_dict(include_sensitive=True),
            "token": token,
            "idle_timeout_minutes": idle_minutes,
            "message": "¡Cuenta verificada exitosamente!"
        }

    @staticmethod
    def resend_code(email: str, purpose: str = "verify") -> dict:
        email = (email or "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user:
            # Generic message avoids email enumeration in production
            return {
                "success": True,
                "message": "Si el correo está registrado, enviaremos un nuevo código de verificación."
            }

        now = datetime.utcnow()
        if user.last_otp_sent_at:
            elapsed = (now - user.last_otp_sent_at).total_seconds()
            if elapsed < Config.OTP_RESEND_COOLDOWN_SECONDS:
                wait_sec = int(Config.OTP_RESEND_COOLDOWN_SECONDS - elapsed)
                raise ValueError(f"Por seguridad espera {wait_sec} segundos antes de solicitar otro código.")

        code = generate_verification_code()
        user.verification_code_hash = hash_otp_code(email, code)
        user.verification_code_expires_at = now + timedelta(minutes=Config.OTP_EXPIRATION_MINUTES)
        user.otp_attempts = 0
        user.last_otp_sent_at = now
        db.session.commit()

        EmailService.send_otp_email(email, user.name, code, purpose=purpose)
        log_security_event("OTP_RESENT", user_id=user.id, email=email, details=f"Reenvío OTP ({purpose})")

        return {
            "success": True,
            "message": f"Se ha enviado un nuevo código de verificación a {email}."
        }

    @staticmethod
    def login(email: str, password: str) -> dict:
        email = (email or "").strip().lower()
        if not email or not password:
            raise ValueError("Debe ingresar correo y contraseña.")

        user = User.query.filter_by(email=email).first()
        now = datetime.utcnow()

        if user and user.locked_until and now < user.locked_until:
            wait_min = max(1, int((user.locked_until - now).total_seconds() // 60) + 1)
            log_security_event("LOGIN_BLOCKED_LOCKED", user_id=user.id, email=email, details="Intento sobre cuenta bloqueada")
            raise AccountLockedError(
                f"Cuenta bloqueada temporalmente por múltiples intentos fallidos. Intente en {wait_min} minuto(s)."
            )

        if not user or not user.check_password(password):
            if user:
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                if user.failed_login_attempts >= Config.MAX_LOGIN_ATTEMPTS:
                    user.locked_until = now + timedelta(minutes=Config.ACCOUNT_LOCKOUT_MINUTES)
                    log_security_event("ACCOUNT_LOCKED", user_id=user.id, email=email, details=f"Bloqueada {Config.ACCOUNT_LOCKOUT_MINUTES} min")
                else:
                    log_security_event("LOGIN_FAILED", user_id=user.id, email=email, details=f"Intento {user.failed_login_attempts}/{Config.MAX_LOGIN_ATTEMPTS}")
                db.session.commit()
            else:
                log_security_event("LOGIN_FAILED_UNKNOWN", email=email, details="Correo no registrado")
            raise ValueError("Credenciales inválidas. Verifique su correo o contraseña.")

        if not user.is_active:
            raise ValueError("Esta cuenta se encuentra temporalmente desactivada.")

        # Reset brute-force counters on valid password
        user.failed_login_attempts = 0
        user.locked_until = None

        # Mandatory first-login email verification
        if not user.is_verified:
            code = generate_verification_code()
            user.verification_code_hash = hash_otp_code(email, code)
            user.verification_code_expires_at = now + timedelta(minutes=Config.OTP_EXPIRATION_MINUTES)
            user.otp_attempts = 0
            user.last_otp_sent_at = now
            db.session.commit()

            EmailService.send_otp_email(email, user.name, code, purpose="verify")
            log_security_event("FIRST_LOGIN_OTP_REQUIRED", user_id=user.id, email=email, details="Cuenta no verificada; código OTP enviado")
            raise AuthVerificationRequiredError("Debes verificar tu correo electrónico antes de iniciar sesión por primera vez.")

        # Check 2FA requirement (Admin/Operador always if configured, user opt-in, or new IP address)
        current_ip = None
        try:
            current_ip = get_client_ip()
        except RuntimeError:
            pass

        is_staff_2fa = Config.REQUIRE_2FA_ADMIN and user.role in ("admin", "operador")
        is_new_ip = bool(user.last_login_ip and current_ip and user.last_login_ip != current_ip)
        requires_2fa = bool(user.two_factor_enabled or is_staff_2fa or is_new_ip)

        if requires_2fa:
            code = generate_verification_code()
            user.verification_code_hash = hash_otp_code(email, code)
            user.verification_code_expires_at = now + timedelta(minutes=Config.OTP_EXPIRATION_MINUTES)
            user.otp_attempts = 0
            user.last_otp_sent_at = now
            db.session.commit()

            EmailService.send_otp_email(email, user.name, code, purpose="2fa")
            challenge_token = create_2fa_challenge_token(user.id, email)
            reason = "nuevo dispositivo/IP" if is_new_ip and not user.two_factor_enabled else "verificación en 2 pasos"
            log_security_event("TWO_FACTOR_CHALLENGE", user_id=user.id, email=email, details=f"OTP 2FA enviado ({reason})")

            return {
                "requires_2fa": True,
                "challenge_token": challenge_token,
                "email": email,
                "message": f"Enviamos un código de seguridad de 6 dígitos a {email} para confirmar tu acceso."
            }

        user.last_login_ip = current_ip
        user.last_login_at = now
        db.session.commit()

        token, _ = create_access_token(user.id, user.email, user.name, user.role)
        idle_minutes = get_idle_timeout_minutes(user.role)
        log_security_event("LOGIN_SUCCESS", user_id=user.id, email=email, details=f"Rol: {user.role}")

        return {
            "user": user.to_dict(include_sensitive=True),
            "token": token,
            "idle_timeout_minutes": idle_minutes
        }

    @staticmethod
    def verify_2fa(challenge_token: str, code: str) -> dict:
        payload = decode_access_token((challenge_token or "").strip())
        if not payload or payload.get("purpose") != "2fa_challenge":
            raise ValueError("La sesión de verificación 2FA ha expirado. Vuelve a iniciar sesión.")

        user = db.session.get(User, int(payload["user_id"]))
        if not user:
            raise ValueError("Usuario no encontrado.")

        if not user.verification_code_hash:
            raise ValueError("No hay un desafío 2FA activo. Inicia sesión nuevamente.")

        if user.verification_code_expires_at and datetime.utcnow() > user.verification_code_expires_at:
            user.verification_code_hash = None
            db.session.commit()
            raise ValueError("El código 2FA ha expirado. Inicia sesión nuevamente.")

        if user.otp_attempts >= Config.OTP_MAX_ATTEMPTS:
            user.verification_code_hash = None
            db.session.commit()
            raise ValueError("Demasiados intentos incorrectos de 2FA. Inicia sesión nuevamente.")

        if not verify_otp_hash(user.email, code, user.verification_code_hash):
            user.otp_attempts = (user.otp_attempts or 0) + 1
            db.session.commit()
            log_security_event("TWO_FACTOR_FAILED", user_id=user.id, email=user.email, details=f"Intento {user.otp_attempts}")
            raise ValueError("El código 2FA ingresado es incorrecto.")

        now = datetime.utcnow()
        user.verification_code_hash = None
        user.verification_code_expires_at = None
        user.otp_attempts = 0
        try:
            user.last_login_ip = get_client_ip()
        except RuntimeError:
            pass
        user.last_login_at = now
        db.session.commit()

        token, _ = create_access_token(user.id, user.email, user.name, user.role)
        idle_minutes = get_idle_timeout_minutes(user.role)
        log_security_event("TWO_FACTOR_SUCCESS", user_id=user.id, email=user.email, details="Acceso 2FA confirmado")

        return {
            "user": user.to_dict(include_sensitive=True),
            "token": token,
            "idle_timeout_minutes": idle_minutes,
            "message": "Verificación en 2 pasos confirmada."
        }

    @staticmethod
    def logout(jti: str, user_id: int = None, email: str = None):
        if jti:
            session = UserSession.query.filter_by(jti=jti).first()
            if session and not session.is_revoked:
                session.is_revoked = True
                db.session.commit()
        log_security_event("LOGOUT", user_id=user_id, email=email, details="Cierre de sesión manual")

    @staticmethod
    def logout_all(user_id: int, email: str = None) -> int:
        active_sessions = UserSession.query.filter_by(user_id=user_id, is_revoked=False).all()
        count = 0
        for s in active_sessions:
            s.is_revoked = True
            count += 1
        db.session.commit()
        log_security_event("LOGOUT_ALL", user_id=user_id, email=email, details=f"{count} sesión(es) revocadas")
        return count

    @staticmethod
    def get_session_status(session: UserSession) -> dict:
        now = datetime.utcnow()
        idle_limit = get_idle_timeout_minutes(session.role)
        deadline = session.last_activity_at + timedelta(minutes=idle_limit)
        remaining_sec = max(0, int((deadline - now).total_seconds()))
        return {
            "role": session.role,
            "idle_timeout_minutes": idle_limit,
            "remaining_idle_seconds": remaining_sec,
            "expires_at": session.expires_at.isoformat()
        }

    @staticmethod
    def get_profile(user_id: int) -> dict:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError("Usuario no encontrado.")

        user_dict = user.to_dict(include_sensitive=True)
        user_dict["total_bookings"] = len(user.bookings)
        user_dict["idle_timeout_minutes"] = get_idle_timeout_minutes(user.role)
        return user_dict

    @staticmethod
    def update_profile(user_id: int, data: dict) -> dict:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError("Usuario no encontrado.")

        if "name" in data and sanitize_text(data["name"], 120):
            user.name = sanitize_text(data["name"], 120)
        if "phone" in data:
            user.phone = sanitize_text(data["phone"], 30)
        if "document_number" in data:
            user.document_number = sanitize_text(data["document_number"], 30)
        if "document_type" in data:
            doc_t = sanitize_text(data["document_type"], 20)
            if doc_t in ("DNI", "Pasaporte", "CE"):
                user.document_type = doc_t
        if "theme_preference" in data:
            theme = (data["theme_preference"] or "light").strip().lower()
            if theme in ("light", "dark"):
                user.theme_preference = theme
        if "avatar_url" in data:
            av = (data["avatar_url"] or "").strip()
            if av == "":
                user.avatar_url = None
            elif av.startswith(("https://", "data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")):
                if len(av) > 200000:
                    raise ValueError("La foto de perfil es demasiado pesada. Intenta con una imagen más pequeña.")
                user.avatar_url = av
            else:
                raise ValueError("Formato de foto de perfil no permitido.")

        db.session.commit()
        return user.to_dict(include_sensitive=True)

    @staticmethod
    def update_security_settings(user_id: int, data: dict, current_jti: str = None) -> dict:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError("Usuario no encontrado.")

        if "two_factor_enabled" in data:
            user.two_factor_enabled = bool(data["two_factor_enabled"])
            log_security_event(
                "2FA_TOGGLED",
                user_id=user.id,
                email=user.email,
                details=f"2FA {'activado' if user.two_factor_enabled else 'desactivado'}"
            )

        new_email = (data.get("new_email") or "").strip().lower()
        new_password = data.get("new_password") or ""
        credentials_changed = bool((new_email and new_email != user.email) or new_password)

        if credentials_changed:
            curr_pwd = data.get("current_password", "")
            if not curr_pwd or not user.check_password(curr_pwd):
                raise ValueError("Debes ingresar tu contraseña actual correcta para actualizar correo o contraseña.")

            if new_email and new_email != user.email:
                if not validate_email(new_email):
                    raise ValueError("El nuevo correo electrónico no tiene un formato válido.")
                exists = User.query.filter(User.email == new_email, User.id != user.id).first()
                if exists:
                    raise ValueError("Ese correo ya está registrado en otra cuenta.")
                old_email = user.email
                user.email = new_email
                log_security_event("EMAIL_CHANGED", user_id=user.id, email=new_email, details=f"Correo cambiado desde {old_email}")

            if new_password:
                ok_pwd, pwd_msg = validate_password_strength(new_password)
                if not ok_pwd:
                    raise ValueError(pwd_msg)
                user.set_password(new_password)
                log_security_event("PASSWORD_CHANGED", user_id=user.id, email=user.email, details="Contraseña actualizada")

            # Revoke other sessions whenever email or password changes
            other_sessions = UserSession.query.filter(
                UserSession.user_id == user.id,
                UserSession.is_revoked == False,
                UserSession.jti != (current_jti or "")
            ).all()
            for s in other_sessions:
                s.is_revoked = True

        db.session.commit()
        result = {"user": user.to_dict(include_sensitive=True)}
        if credentials_changed:
            # Issue updated JWT reflecting new email / credentials while revoking old session
            if current_jti:
                old_sess = UserSession.query.filter_by(jti=current_jti).first()
                if old_sess:
                    old_sess.is_revoked = True
                    db.session.commit()
            token, _ = create_access_token(user.id, user.email, user.name, user.role)
            result["token"] = token
            result["idle_timeout_minutes"] = get_idle_timeout_minutes(user.role)
        return result

    @staticmethod
    def get_security_activity(user_id: int, limit: int = 10) -> list:
        logs = (
            SecurityAuditLog.query
            .filter_by(user_id=user_id)
            .order_by(SecurityAuditLog.created_at.desc())
            .limit(limit)
            .all()
        )
        return [item.to_dict() for item in logs]
