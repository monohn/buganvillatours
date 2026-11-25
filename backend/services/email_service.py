import smtplib
import ssl
from email.message import EmailMessage
from datetime import datetime
import requests
from flask import current_app
from backend.config import Config


class EmailService:
    """
    Production-ready Email Dispatch Service.
    Supports Resend API, Brevo API, and SMTP TLS.
    In test/dev without external credentials, logs cleanly and records into in-memory test outbox.
    """
    _test_outbox = []

    @classmethod
    def clear_outbox(cls):
        cls._test_outbox.clear()

    @classmethod
    def get_last_code(cls, email: str) -> str:
        email_low = email.strip().lower()
        for item in reversed(cls._test_outbox):
            if item.get("to") == email_low and item.get("otp_code"):
                return item["otp_code"]
        return ""

    @classmethod
    def send_otp_email(cls, to_email: str, name: str, code: str, purpose: str = "verify") -> bool:
        to_email = to_email.strip().lower()
        safe_name = (name or "Viajero").strip()

        if purpose == "2fa":
            subject = "Código de Seguridad 2FA - Buganvilla Tours"
            headline = "Verificación en 2 Pasos"
            intro = (
                "Detectamos un inicio de sesión que requiere verificación adicional. "
                "Ingresa el siguiente código temporal para acceder a tu cuenta:"
            )
        else:
            subject = "Verifica tu cuenta - Buganvilla Tours"
            headline = "Código de Verificación de Cuenta"
            intro = (
                "Gracias por registrarte en Buganvilla Tours. Para proteger tus datos y activar "
                "tu primer inicio de sesión, ingresa el siguiente código de verificación:"
            )

        expires_min = Config.OTP_EXPIRATION_MINUTES
        html_body = f"""
        <div style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; max-width: 520px; margin: 0 auto; padding: 28px; border: 1px solid #E7DFD3; border-radius: 14px; background: #FFFFFF;">
          <h2 style="color: #4B1A73; margin-top: 0;">Buganvilla Tours · {headline}</h2>
          <p style="color: #374151; font-size: 15px;">Hola <strong>{safe_name}</strong>,</p>
          <p style="color: #4B5563; font-size: 14px; line-height: 1.6;">{intro}</p>
          <div style="margin: 24px 0; padding: 18px; text-align: center; background: #FAF8F5; border: 2px dashed #E2C275; border-radius: 10px;">
            <span style="font-size: 30px; font-weight: 800; letter-spacing: 8px; color: #320F52;">{code}</span>
          </div>
          <p style="color: #6B7280; font-size: 12px;">
            Este código expira en <strong>{expires_min} minutos</strong>. Nunca lo compartas con nadie.
            Si no solicitaste este acceso, ignora este mensaje.
          </p>
        </div>
        """
        text_body = (
            f"Buganvilla Tours - {headline}\n\n"
            f"Hola {safe_name},\n{intro}\n\n"
            f"Código: {code}\nVálido por {expires_min} minutos.\n"
        )

        # Record in test outbox when running automated tests
        is_testing = False
        try:
            is_testing = bool(current_app and current_app.config.get("TESTING"))
        except RuntimeError:
            is_testing = False

        if is_testing:
            cls._test_outbox.append({
                "to": to_email,
                "subject": subject,
                "otp_code": code,
                "purpose": purpose,
                "sent_at": datetime.utcnow().isoformat()
            })

        provider = Config.EMAIL_PROVIDER

        # 1. Resend HTTP API
        if (provider in ("auto", "resend")) and Config.RESEND_API_KEY and not is_testing:
            try:
                resp = requests.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {Config.RESEND_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": Config.EMAIL_FROM,
                        "to": [to_email],
                        "subject": subject,
                        "html": html_body,
                        "text": text_body,
                    },
                    timeout=8,
                )
                if resp.status_code in (200, 201):
                    return True
                print(f"[EMAIL][RESEND] Error {resp.status_code}: {resp.text}")
            except Exception as exc:
                print(f"[EMAIL][RESEND] Exception: {exc}")

        # 2. Brevo HTTP API
        if (provider in ("auto", "brevo")) and Config.BREVO_API_KEY and not is_testing:
            try:
                sender_email = Config.COMPANY_EMAIL
                resp = requests.post(
                    "https://api.brevo.com/v3/smtp/email",
                    headers={
                        "api-key": Config.BREVO_API_KEY,
                        "Content-Type": "application/json",
                    },
                    json={
                        "sender": {"name": Config.COMPANY_NAME, "email": sender_email},
                        "to": [{"email": to_email, "name": safe_name}],
                        "subject": subject,
                        "htmlContent": html_body,
                        "textContent": text_body,
                    },
                    timeout=8,
                )
                if resp.status_code in (200, 201, 202):
                    return True
                print(f"[EMAIL][BREVO] Error {resp.status_code}: {resp.text}")
            except Exception as exc:
                print(f"[EMAIL][BREVO] Exception: {exc}")

        # 3. Standard SMTP TLS
        if (provider in ("auto", "smtp")) and Config.SMTP_HOST and Config.SMTP_USER and Config.SMTP_PASSWORD and not is_testing:
            try:
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = Config.EMAIL_FROM or Config.SMTP_USER
                msg["To"] = to_email
                msg.set_content(text_body)
                msg.add_alternative(html_body, subtype="html")

                context = ssl.create_default_context()
                with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT, timeout=10) as server:
                    server.starttls(context=context)
                    server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
                    server.send_message(msg)
                return True
            except Exception as exc:
                print(f"[EMAIL][SMTP] Exception: {exc}")

        # Dev/Test fallback log (never exposed in HTTP JSON responses)
        if not Config.PRODUCTION or is_testing:
            print(f"📧 [DEV MAIL] Para: {to_email} | Asunto: {subject} | OTP: {code}")
            return True

        print(f"⚠️ [EMAIL] No hay proveedor de correo configurado en producción para enviar OTP a {to_email}.")
        return False
