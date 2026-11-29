import html
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import parseaddr
from datetime import datetime
import requests
from flask import current_app
from backend.config import Config
from backend.time_utils import now_lima, format_lima_datetime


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
    def record_simulated_otp(cls, to_email: str, code: str, purpose: str = "2fa"):
        cls._test_outbox.append({
            "to": (to_email or "").strip().lower(),
            "subject": f"Código simulado ({purpose})",
            "otp_code": code,
            "purpose": purpose,
            "sent_at": now_lima().isoformat(),
        })

    @classmethod
    def get_last_code(cls, email: str) -> str:
        email_low = email.strip().lower()
        for item in reversed(cls._test_outbox):
            if item.get("to") == email_low and item.get("otp_code"):
                return item["otp_code"]
        return ""

    @classmethod
    def get_last_reset_token(cls, email: str) -> str:
        email_low = email.strip().lower()
        for item in reversed(cls._test_outbox):
            if item.get("to") == email_low and item.get("reset_token"):
                return item["reset_token"]
        return ""

    @classmethod
    def get_last_voucher_email(cls, email: str) -> dict:
        email_low = email.strip().lower()
        for item in reversed(cls._test_outbox):
            if item.get("to") == email_low and item.get("voucher_code"):
                return item
        return {}

    @classmethod
    def _dispatch_email(cls, to_email: str, safe_name: str, subject: str, html_body: str, text_body: str, test_meta: dict = None) -> bool:
        to_email = to_email.strip().lower()
        is_testing = False
        try:
            is_testing = bool(current_app and current_app.config.get("TESTING"))
        except RuntimeError:
            is_testing = False

        if is_testing:
            record = {
                "to": to_email,
                "subject": subject,
                "sent_at": now_lima().isoformat()
            }
            if test_meta:
                record.update(test_meta)
            cls._test_outbox.append(record)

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
                parsed_name, parsed_email = parseaddr(Config.EMAIL_FROM or "")
                sender_name = parsed_name or Config.COMPANY_NAME
                sender_email = parsed_email or Config.COMPANY_EMAIL
                resp = requests.post(
                    "https://api.brevo.com/v3/smtp/email",
                    headers={
                        "api-key": Config.BREVO_API_KEY,
                        "Content-Type": "application/json",
                    },
                    json={
                        "sender": {"name": sender_name, "email": sender_email},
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

        if not Config.PRODUCTION or is_testing:
            detail = (
                (test_meta.get("otp_code") if test_meta else None)
                or (test_meta.get("reset_link") if test_meta else None)
                or (test_meta.get("voucher_code") if test_meta else None)
                or ""
            )
            print(f"📧 [DEV MAIL] Para: {to_email} | Asunto: {subject} | {detail}")
            return True

        print(f"⚠️ [EMAIL] No hay proveedor configurado en producción para enviar correo a {to_email}.")
        return False

    @classmethod
    def send_otp_email(cls, to_email: str, name: str, code: str, purpose: str = "verify") -> bool:
        safe_name = html.escape((name or "Viajero").strip())

        if purpose == "2fa":
            subject = "Código de Seguridad 2FA - Buganvilla Tours"
            headline = "Verificación en 2 Pasos"
            intro = (
                "Detectamos un inicio de sesión que requiere verificación adicional. "
                "Ingresa el siguiente código temporal para acceder a tu cuenta:"
            )
        elif purpose == "credential_change":
            subject = "Confirma tu cambio de contraseña o correo - Buganvilla Tours"
            headline = "Verificación de Cambio de Credenciales"
            intro = (
                "Has solicitado actualizar tu contraseña o correo electrónico desde el Panel Cliente. "
                "Para proteger tu cuenta, ingresa este código de confirmación:"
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
            Si no solicitaste esta acción, te recomendamos cambiar tu contraseña de inmediato.
          </p>
        </div>
        """
        text_body = (
            f"Buganvilla Tours - {headline}\n\n"
            f"Hola {(name or 'Viajero').strip()},\n{intro}\n\n"
            f"Código: {code}\nVálido por {expires_min} minutos.\n"
        )
        return cls._dispatch_email(to_email, safe_name, subject, html_body, text_body, {"otp_code": code, "purpose": purpose})

    @classmethod
    def send_password_reset_email(cls, to_email: str, name: str, reset_link: str, raw_token: str) -> bool:
        safe_name = html.escape((name or "Viajero").strip())
        safe_link = html.escape(reset_link)
        subject = "Restablecer tu contraseña - Buganvilla Tours"

        html_body = f"""
        <div style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; max-width: 520px; margin: 0 auto; padding: 28px; border: 1px solid #E7DFD3; border-radius: 14px; background: #FFFFFF;">
          <h2 style="color: #4B1A73; margin-top: 0;">Buganvilla Tours · Recuperar Acceso</h2>
          <p style="color: #374151; font-size: 15px;">Hola <strong>{safe_name}</strong>,</p>
          <p style="color: #4B5563; font-size: 14px; line-height: 1.6;">
            Recibimos una solicitud para cambiar la contraseña de tu cuenta registrada. Haz clic en el botón seguro de abajo para crear una nueva contraseña:
          </p>
          <div style="margin: 26px 0; text-align: center;">
            <a href="{safe_link}" style="display: inline-block; padding: 14px 28px; background: #4B1A73; color: #FFFFFF; text-decoration: none; font-weight: 700; border-radius: 999px; font-size: 14px;">
              Cambiar mi Contraseña
            </a>
          </div>
          <p style="color: #6B7280; font-size: 12px; word-break: break-all;">
            Si el botón no funciona, copia y pega este enlace en tu navegador:<br>
            <a href="{safe_link}" style="color: #4B1A73;">{safe_link}</a>
          </p>
          <p style="color: #6B7280; font-size: 12px; margin-top: 16px;">
            Este enlace es de un solo uso y expira en <strong>15 minutos</strong>. Si no solicitaste este cambio, puedes ignorar este mensaje de forma segura.
          </p>
        </div>
        """
        text_body = (
            f"Buganvilla Tours - Restablecer Contraseña\n\n"
            f"Hola {(name or 'Viajero').strip()},\n"
            f"Ingresa al siguiente enlace seguro (válido por 15 minutos, un solo uso) para cambiar tu contraseña:\n"
            f"{reset_link}\n"
        )
        return cls._dispatch_email(to_email, safe_name, subject, html_body, text_body, {"reset_token": raw_token, "reset_link": reset_link})

    @classmethod
    def send_voucher_email(cls, to_email: str, voucher: dict) -> bool:
        """Automatically send the official electronic receipt / travel voucher via email."""
        voucher = voucher or {}
        traveler = voucher.get("traveler", {})
        tour = voucher.get("tour", {})
        details = voucher.get("booking_details", {})
        pay = voucher.get("payment_details", {})
        company = voucher.get("company", {})

        ref_code = str(voucher.get("reference_code") or "BGN-OFICIAL")
        issue_date = str(voucher.get("issue_date") or format_lima_datetime())
        titular_name = str(traveler.get("titular_name") or "Viajero")
        tour_name = str(tour.get("name") or "Experiencia Buganvilla")
        tour_date = str(details.get("tour_date") or "--")
        travelers_count = str(details.get("travelers") or 1)
        hotel_pickup = str(traveler.get("hotel_pickup") or "A coordinar con el operador")
        method = str(pay.get("method") or "PAGO")
        approval_code = str(pay.get("approval_code") or "--")
        transaction_code = str(pay.get("transaction_code") or "--")
        total_paid = str(pay.get("amount_paid") or details.get("total_amount") or "")
        company_name = str(company.get("name") or Config.COMPANY_NAME)
        company_ruc = str(company.get("ruc") or Config.COMPANY_RUC)
        company_license = str(company.get("license") or Config.COMPANY_DIRCETUR)

        safe_name = html.escape(titular_name)
        safe_ref = html.escape(ref_code)
        safe_issue = html.escape(issue_date)
        safe_tour = html.escape(tour_name)
        safe_date = html.escape(tour_date)
        safe_pax = html.escape(travelers_count)
        safe_pickup = html.escape(hotel_pickup)
        safe_method = html.escape(method)
        safe_approval = html.escape(approval_code)
        safe_tx = html.escape(transaction_code)
        safe_total = html.escape(total_paid)
        safe_company = html.escape(company_name)
        safe_ruc = html.escape(company_ruc)
        safe_license = html.escape(company_license)

        subject = f"Comprobante de Reserva {ref_code} - Buganvilla Tours"
        html_body = f"""
        <div style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; max-width: 580px; margin: 0 auto; padding: 28px; border: 1px solid #E7DFD3; border-radius: 16px; background: #FFFFFF; color: #1E1726;">
          <div style="background: linear-gradient(135deg, #210738, #4B1A73); padding: 22px 24px; border-radius: 12px; color: #FFFFFF; margin-bottom: 22px;">
            <div style="font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: #E2C275; font-weight: 700;">Comprobante Oficial de Reserva</div>
            <h2 style="margin: 6px 0 4px 0; font-size: 22px; color: #FFFFFF;">{safe_company}</h2>
            <div style="font-size: 12px; color: rgba(255,255,255,0.82);">RUC {safe_ruc} · {safe_license}</div>
          </div>

          <p style="font-size: 15px; color: #374151; margin-bottom: 16px;">
            Hola <strong>{safe_name}</strong>, tu pago fue confirmado exitosamente. Aquí tienes tu comprobante electrónico:
          </p>

          <div style="padding: 20px; border: 2px dashed #E2C275; border-radius: 12px; background: #FAF8F5; margin-bottom: 20px;">
            <table style="width: 100%; border-collapse: collapse; font-size: 14px;">
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Código de Reserva:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 800; color: #4B1A73;">{safe_ref}</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Fecha de Emisión:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 600;">{safe_issue}</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Experiencia Turística:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 700;">{safe_tour}</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Fecha de Salida:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 700;">{safe_date}</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Viajeros:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 700;">{safe_pax} persona(s)</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Punto de Recojo:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 600;">{safe_pickup}</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Método de Pago:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 700;">{safe_method}</td>
              </tr>
              <tr>
                <td style="padding: 6px 0; color: #6B7280;">Código de Operación:</td>
                <td style="padding: 6px 0; text-align: right; font-weight: 600;">{safe_tx} (Aprob: {safe_approval})</td>
              </tr>
              <tr>
                <td colspan="2" style="border-top: 1px solid #E5DEC9; padding-top: 12px;"></td>
              </tr>
              <tr>
                <td style="padding: 4px 0; font-size: 15px; font-weight: 700; color: #1E1726;">Total Pagado:</td>
                <td style="padding: 4px 0; text-align: right; font-size: 18px; font-weight: 800; color: #4B1A73;">{safe_total}</td>
              </tr>
            </table>
          </div>

          <p style="font-size: 12px; color: #6B7280; line-height: 1.5; margin: 0;">
            Presenta este código de reserva el día de tu experiencia. Puedes revisar o actualizar tus reservas ingresando a tu cuenta en Buganvilla Tours.
          </p>
        </div>
        """
        text_body = (
            f"Comprobante de Reserva - {company_name}\n\n"
            f"Hola {titular_name},\n"
            f"Tu pago ha sido confirmado.\n\n"
            f"Código de Reserva: {ref_code}\n"
            f"Experiencia: {tour_name}\n"
            f"Fecha de Salida: {tour_date}\n"
            f"Viajeros: {travelers_count}\n"
            f"Punto de Recojo: {hotel_pickup}\n"
            f"Método de Pago: {method}\n"
            f"Operación: {transaction_code} (Aprobación: {approval_code})\n"
            f"Total Pagado: {total_paid}\n\n"
            f"Gracias por viajar con {company_name}."
        )
        return cls._dispatch_email(
            to_email,
            safe_name,
            subject,
            html_body,
            text_body,
            {"voucher_code": ref_code, "amount_paid": total_paid},
        )
