import urllib.parse
from backend.models import db, ContactMessage
from backend.config import Config
from backend.security import validate_email, sanitize_text


class ContactService:
    @staticmethod
    def save_message(name: str, email: str, message: str, phone: str = "", tour_interest: str = "") -> dict:
        clean_name = sanitize_text(name, 120)
        if not clean_name or len(clean_name) < 2:
            raise ValueError("El nombre es obligatorio.")

        email = (email or "").strip().lower()
        if not validate_email(email):
            raise ValueError("El correo electrónico no tiene un formato válido.")

        clean_msg = sanitize_text(message, 1200)
        if not clean_msg or len(clean_msg) < 5:
            raise ValueError("El mensaje debe contener al menos 5 caracteres.")

        clean_phone = sanitize_text(phone, 30)
        clean_tour = sanitize_text(tour_interest, 150)

        msg_record = ContactMessage(
            name=clean_name,
            email=email,
            phone=clean_phone,
            tour_interest=clean_tour,
            message=clean_msg,
            status="nuevo"
        )
        db.session.add(msg_record)
        db.session.commit()

        wa_text = (
            f"Hola Buganvilla Tours,\n"
            f"Mi nombre es *{clean_name}*.\n"
            f"Deseo consultar sobre: *{clean_tour or 'Tours en Ica/Paracas'}*.\n\n"
            f"*Mensaje:* {clean_msg}\n"
            f"*Correo:* {email}\n"
            f"*Teléfono:* {clean_phone or 'No especificado'}\n\n"
            f"Quedo atento a su respuesta. Muchas gracias."
        )
        encoded_wa = urllib.parse.quote(wa_text)
        whatsapp_url = f"https://wa.me/{Config.WHATSAPP_NUMBER}?text={encoded_wa}"

        return {
            "success": True,
            "message": "Mensaje recibido correctamente. Nos pondremos en contacto contigo a la brevedad.",
            "contact_id": msg_record.id,
            "whatsapp_direct_url": whatsapp_url
        }

    @staticmethod
    def get_whatsapp_support_url(custom_message: str = "") -> str:
        clean_custom = sanitize_text(custom_message, 400)
        base_msg = clean_custom or "Hola Buganvilla Tours, deseo recibir asesoría para mi viaje a Ica y Paracas."
        encoded = urllib.parse.quote(base_msg)
        return f"https://wa.me/{Config.WHATSAPP_NUMBER}?text={encoded}"
