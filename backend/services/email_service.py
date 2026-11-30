import html
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import parseaddr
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
            if item.get("to") == email_low and item.get("voucher_code") and item.get("email_type", "voucher") == "voucher":
                return item
        return {}

    @classmethod
    def get_voucher_emails(cls, email: str) -> list:
        email_low = email.strip().lower()
        return [
            item for item in cls._test_outbox
            if item.get("to") == email_low and item.get("voucher_code") and item.get("email_type", "voucher") == "voucher"
        ]

    @classmethod
    def get_last_cancellation_email(cls, email: str) -> dict:
        email_low = email.strip().lower()
        for item in reversed(cls._test_outbox):
            if item.get("to") == email_low and item.get("email_type") == "cancellation":
                return item
        return {}

    @staticmethod
    def _clean_plain_name(raw_name: str) -> str:
        cleaned = " ".join((raw_name or "Viajero").split())
        return cleaned[:100] or "Viajero"

    @classmethod
    def _post_json_with_retry(cls, url: str, headers: dict, payload: dict, provider_tag: str, ok_statuses: tuple) -> bool:
        for attempt in range(2):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=10)
                if resp.status_code in ok_statuses:
                    return True
                print(f"[EMAIL][{provider_tag}] Error {resp.status_code}: {resp.text}")
                if resp.status_code not in (429, 500, 502, 503, 504):
                    return False
            except Exception as exc:
                print(f"[EMAIL][{provider_tag}] Exception (attempt {attempt + 1}): {exc}")
            if attempt == 0:
                time.sleep(0.35)
        return False

    @classmethod
    def _render_minimal_email(cls, tag: str, title: str, greeting_name: str, intro: str, body_html: str, note: str = "") -> str:
        """Render a minimalist, clean Buganvilla Tours email template shared across transactional messages."""
        safe_tag = html.escape(tag)
        safe_title = html.escape(title)
        safe_name = html.escape(cls._clean_plain_name(greeting_name))
        safe_intro = html.escape(intro)
        safe_note = html.escape(note) if note else ""

        company_name = html.escape(Config.COMPANY_NAME)
        company_ruc = html.escape(Config.COMPANY_RUC)
        company_license = html.escape(Config.COMPANY_DIRCETUR)
        company_address = html.escape(Config.COMPANY_ADDRESS)
        company_whatsapp = html.escape(Config.WHATSAPP_DISPLAY)
        company_email = html.escape(Config.COMPANY_EMAIL)

        note_block = (
            f'<p style="margin: 18px 0 0 0; font-size: 12px; color: #6E6878; line-height: 1.5;">{safe_note}</p>'
            if safe_note else ""
        )

        return f"""
        <div style="background-color: #F7F6F9; padding: 28px 14px; font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; color: #1E1A24;">
          <div style="max-width: 520px; margin: 0 auto; background: #FFFFFF; border: 1px solid #EAE5F0; border-top: 3px solid #5C2E82; border-radius: 10px; overflow: hidden;">
            <div style="padding: 20px 26px 14px 26px; border-bottom: 1px solid #F0ECF4;">
              <div style="font-size: 14px; font-weight: 800; letter-spacing: 0.06em; color: #5C2E82; text-transform: uppercase;">
                Buganvilla Tours <span style="color: #C49E57;">·</span> Ica, Perú
              </div>
              <div style="font-size: 11px; color: #7C7587; margin-top: 3px;">
                Agencia Oficial · Huacachina · Paracas · Nasca
              </div>
            </div>

            <div style="padding: 24px 26px;">
              <div style="font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #8A6D3B; margin-bottom: 6px;">
                {safe_tag}
              </div>
              <h1 style="margin: 0 0 14px 0; font-size: 19px; font-weight: 700; color: #1E1A24; line-height: 1.3;">
                {safe_title}
              </h1>
              <p style="margin: 0 0 12px 0; font-size: 14px; color: #2D2736;">
                Hola <strong>{safe_name}</strong>,
              </p>
              <p style="margin: 0 0 18px 0; font-size: 13.5px; color: #4E4859; line-height: 1.55;">
                {safe_intro}
              </p>

              {body_html}
              {note_block}
            </div>

            <div style="padding: 16px 26px; background: #FAF9FC; border-top: 1px solid #F0ECF4; font-size: 11px; color: #7C7587; line-height: 1.5;">
              <div style="font-weight: 700; color: #4E4859;">{company_name} · RUC {company_ruc}</div>
              <div>{company_license} · {company_address}</div>
              <div>WhatsApp: {company_whatsapp} · {company_email}</div>
            </div>
          </div>
        </div>
        """

    @staticmethod
    def _render_detail_rows(rows: list, highlight_row: tuple = None) -> str:
        row_html = []
        for label, value in rows:
            row_html.append(
                f'<tr>'
                f'<td style="padding: 7px 0; font-size: 13px; color: #6E6878; border-bottom: 1px solid #F3EFF7;">{html.escape(str(label))}</td>'
                f'<td style="padding: 7px 0; font-size: 13px; font-weight: 600; color: #1E1A24; text-align: right; border-bottom: 1px solid #F3EFF7;">{html.escape(str(value))}</td>'
                f'</tr>'
            )
        if highlight_row:
            h_label, h_value, h_color = highlight_row
            row_html.append(
                f'<tr>'
                f'<td style="padding: 11px 0 4px 0; font-size: 13.5px; font-weight: 700; color: #1E1A24;">{html.escape(str(h_label))}</td>'
                f'<td style="padding: 11px 0 4px 0; font-size: 16px; font-weight: 800; color: {h_color}; text-align: right;">{html.escape(str(h_value))}</td>'
                f'</tr>'
            )
        return (
            '<div style="background: #FAF9FC; border: 1px solid #ECE7F2; border-radius: 8px; padding: 14px 18px;">'
            f'<table style="width: 100%; border-collapse: collapse;">{"".join(row_html)}</table>'
            '</div>'
        )

    @classmethod
    def _dispatch_email(cls, to_email: str, recipient_name: str, subject: str, html_body: str, text_body: str, test_meta: dict = None) -> bool:
        to_email = (to_email or "").strip().lower()
        if not to_email:
            return False
        plain_name = cls._clean_plain_name(recipient_name)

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
            ok = cls._post_json_with_retry(
                "https://api.resend.com/emails",
                {
                    "Authorization": f"Bearer {Config.RESEND_API_KEY}",
                    "Content-Type": "application/json",
                },
                {
                    "from": Config.EMAIL_FROM,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                    "text": text_body,
                },
                "RESEND",
                (200, 201),
            )
            if ok:
                return True

        # 2. Brevo HTTP API
        if (provider in ("auto", "brevo")) and Config.BREVO_API_KEY and not is_testing:
            parsed_name, parsed_email = parseaddr(Config.EMAIL_FROM or "")
            sender_name = parsed_name or Config.COMPANY_NAME
            sender_email = parsed_email or Config.COMPANY_EMAIL
            ok = cls._post_json_with_retry(
                "https://api.brevo.com/v3/smtp/email",
                {
                    "api-key": Config.BREVO_API_KEY,
                    "Content-Type": "application/json",
                },
                {
                    "sender": {"name": sender_name, "email": sender_email},
                    "to": [{"email": to_email, "name": plain_name}],
                    "subject": subject,
                    "htmlContent": html_body,
                    "textContent": text_body,
                },
                "BREVO",
                (200, 201, 202),
            )
            if ok:
                return True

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
        plain_name = cls._clean_plain_name(name)

        if purpose == "2fa":
            subject = "Código de Seguridad 2FA - Buganvilla Tours"
            tag = "Seguridad de Cuenta"
            headline = "Verificación en 2 Pasos"
            intro = "Ingresa el siguiente código temporal para completar tu inicio de sesión:"
        elif purpose == "credential_change":
            subject = "Confirma tu cambio de contraseña o correo - Buganvilla Tours"
            tag = "Seguridad de Cuenta"
            headline = "Confirmación de Cambio"
            intro = "Solicitaste actualizar tu contraseña o correo electrónico. Ingresa este código para confirmar:"
        else:
            subject = "Verifica tu cuenta - Buganvilla Tours"
            tag = "Registro de Viajero"
            headline = "Verifica tu Correo"
            intro = "Gracias por registrarte en Buganvilla Tours. Ingresa este código para activar tu cuenta:"

        expires_min = Config.OTP_EXPIRATION_MINUTES
        body_html = (
            '<div style="padding: 16px; text-align: center; background: #FAF9FC; border: 1px solid #ECE7F2; border-radius: 8px;">'
            f'<span style="font-size: 28px; font-weight: 800; letter-spacing: 7px; color: #5C2E82;">{html.escape(str(code))}</span>'
            '</div>'
        )
        note = f"Este código vence en {expires_min} minutos. Si no solicitaste esta acción, ignora este mensaje."
        html_body = cls._render_minimal_email(tag, headline, plain_name, intro, body_html, note)
        text_body = (
            f"Buganvilla Tours - {headline}\n\n"
            f"Hola {plain_name},\n{intro}\n\n"
            f"Código: {code}\nVálido por {expires_min} minutos.\n"
        )
        return cls._dispatch_email(to_email, plain_name, subject, html_body, text_body, {"otp_code": code, "purpose": purpose})

    @classmethod
    def send_password_reset_email(cls, to_email: str, name: str, reset_link: str, raw_token: str) -> bool:
        plain_name = cls._clean_plain_name(name)
        safe_link = html.escape(reset_link)
        subject = "Restablecer tu contraseña - Buganvilla Tours"

        body_html = f"""
        <div style="text-align: center; margin: 18px 0;">
          <a href="{safe_link}" style="display: inline-block; padding: 12px 24px; background: #5C2E82; color: #FFFFFF; text-decoration: none; font-weight: 700; border-radius: 8px; font-size: 13.5px;">
            Restablecer Contraseña
          </a>
        </div>
        <div style="font-size: 11.5px; color: #7C7587; word-break: break-all;">
          Enlace directo: <a href="{safe_link}" style="color: #5C2E82;">{safe_link}</a>
        </div>
        """
        html_body = cls._render_minimal_email(
            "Recuperación de Acceso",
            "Restablecer Contraseña",
            plain_name,
            "Recibimos una solicitud para actualizar tu contraseña en Buganvilla Tours.",
            body_html,
            "Este enlace es de un solo uso y expira en 15 minutos. Si no lo solicitaste, ignora este mensaje.",
        )
        text_body = (
            f"Buganvilla Tours - Restablecer Contraseña\n\n"
            f"Hola {plain_name},\n"
            f"Ingresa al siguiente enlace (válido por 15 minutos, un solo uso):\n"
            f"{reset_link}\n"
        )
        return cls._dispatch_email(to_email, plain_name, subject, html_body, text_body, {"reset_token": raw_token, "reset_link": reset_link})

    @classmethod
    def send_voucher_email(cls, to_email: str, voucher: dict) -> bool:
        """Automatically send a minimalist branded electronic voucher for each purchase."""
        voucher = voucher or {}
        traveler = voucher.get("traveler", {})
        tour = voucher.get("tour", {})
        details = voucher.get("booking_details", {})
        pay = voucher.get("payment_details", {})
        company = voucher.get("company", {})

        ref_code = str(voucher.get("reference_code") or "BGN-OFICIAL")
        issue_date = str(voucher.get("issue_date") or format_lima_datetime())
        titular_name = cls._clean_plain_name(str(traveler.get("titular_name") or "Viajero"))
        tour_name = str(tour.get("name") or "Experiencia Buganvilla")
        tour_date = str(details.get("tour_date") or "--")
        travelers_count = str(details.get("travelers") or 1)
        hotel_pickup = str(traveler.get("hotel_pickup") or "A coordinar")
        method = str(pay.get("method") or "PAGO")
        approval_code = str(pay.get("approval_code") or "--")
        transaction_code = str(pay.get("transaction_code") or "--")
        total_paid = str(pay.get("amount_paid") or details.get("total_amount") or "")
        company_name = str(company.get("name") or Config.COMPANY_NAME)

        subject = f"Comprobante de Reserva {ref_code} - Buganvilla Tours"
        body_html = cls._render_detail_rows(
            rows=[
                ("Código de reserva", ref_code),
                ("Experiencia", tour_name),
                ("Fecha de salida", tour_date),
                ("Viajeros", f"{travelers_count} persona(s)"),
                ("Punto de recojo", hotel_pickup),
                ("Método / Operación", f"{method} · {transaction_code} (Aprob: {approval_code})"),
                ("Emisión", issue_date),
            ],
            highlight_row=("Total pagado", total_paid, "#5C2E82"),
        )
        html_body = cls._render_minimal_email(
            "Comprobante Electrónico",
            f"Reserva Confirmada · {ref_code}",
            titular_name,
            "Tu pago fue confirmado. Conserva este comprobante para presentarlo el día de tu salida.",
            body_html,
            "Puedes gestionar tus reservas en cualquier momento desde Mi Panel Cliente en Buganvilla Tours.",
        )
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
            titular_name,
            subject,
            html_body,
            text_body,
            {"email_type": "voucher", "voucher_code": ref_code, "amount_paid": total_paid},
        )

    @classmethod
    def send_cancellation_email(cls, to_email: str, cancellation: dict) -> bool:
        """Send minimalist branded email confirming a booking/package cancellation."""
        data = cancellation or {}
        ref_code = str(data.get("reference_code") or "BGN-OFICIAL")
        titular_name = cls._clean_plain_name(str(data.get("titular_name") or "Viajero"))
        tour_name = str(data.get("package_name") or "Experiencia Buganvilla")
        tour_date = str(data.get("booking_date") or "--")
        travelers_count = str(data.get("travelers") or 1)
        total_formatted = str(data.get("total_formatted") or "--")
        payment_info = str(data.get("payment_summary") or "Sin cargo / Reserva pendiente")
        cancelled_at = str(data.get("cancelled_at") or format_lima_datetime())
        cancelled_by = str(data.get("cancelled_by") or "cliente")

        actor_note = (
            "Confirmamos la cancelación de tu paquete turístico según tu solicitud en Buganvilla Tours."
            if cancelled_by != "admin"
            else "Te informamos que tu reserva en Buganvilla Tours ha sido marcada como cancelada."
        )

        subject = f"Cancelación Confirmada {ref_code} - Buganvilla Tours"
        body_html = cls._render_detail_rows(
            rows=[
                ("Código de reserva", ref_code),
                ("Paquete turístico", tour_name),
                ("Fecha programada", tour_date),
                ("Viajeros", f"{travelers_count} persona(s)"),
                ("Monto del paquete", total_formatted),
                ("Pago registrado", payment_info),
                ("Fecha de cancelación", cancelled_at),
            ],
            highlight_row=("Estado actual", "CANCELADA", "#B91C1C"),
        )
        html_body = cls._render_minimal_email(
            "Confirmación de Cancelación",
            f"Reserva Cancelada · {ref_code}",
            titular_name,
            actor_note,
            body_html,
            "Si ya realizaste un pago y necesitas coordinar reprogramación o devolución, escríbenos por WhatsApp indicando tu código de reserva.",
        )
        text_body = (
            f"Confirmación de Cancelación - {Config.COMPANY_NAME}\n\n"
            f"Hola {titular_name},\n"
            f"{actor_note}\n\n"
            f"Código de Reserva: {ref_code}\n"
            f"Paquete: {tour_name}\n"
            f"Fecha Programada: {tour_date}\n"
            f"Viajeros: {travelers_count}\n"
            f"Monto: {total_formatted}\n"
            f"Pago: {payment_info}\n"
            f"Cancelada el: {cancelled_at}\n"
            f"Estado: CANCELADA\n"
        )
        return cls._dispatch_email(
            to_email,
            titular_name,
            subject,
            html_body,
            text_body,
            {"email_type": "cancellation", "voucher_code": ref_code},
        )
