import urllib.parse
from datetime import datetime, date
from backend.models import db, Booking, TourPackage, User
from backend.services.currency_service import CurrencyService
from backend.config import Config
from backend.security import (
    generate_booking_access_token,
    log_security_event,
    sanitize_text,
    validate_email,
)


class BookingService:
    @staticmethod
    def create_booking(
        package_id: int,
        booking_date_str: str,
        travelers: int,
        titular_name: str,
        titular_doc: str,
        titular_phone: str,
        titular_email: str,
        hotel_pickup: str = "",
        notes: str = "",
        user_id: int = None,
        currency: str = "PEN"
    ) -> dict:
        package = TourPackage.query.filter_by(id=package_id, is_active=True).first()
        if not package:
            raise ValueError("El paquete turístico seleccionado no existe o no está disponible.")

        try:
            b_date = datetime.strptime((booking_date_str or "").strip(), "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Formato de fecha inválido. Debe ser AAAA-MM-DD.")

        if b_date < date.today():
            raise ValueError("La fecha de reserva no puede ser anterior a hoy.")

        if not travelers or int(travelers) < 1:
            raise ValueError("Debe reservar para al menos 1 viajero.")

        travelers = int(travelers)
        if travelers > package.max_capacity:
            raise ValueError(f"La capacidad máxima para este tour es de {package.max_capacity} personas.")

        clean_name = sanitize_text(titular_name, 120)
        clean_doc = sanitize_text(titular_doc, 30)
        clean_phone = sanitize_text(titular_phone, 30)
        clean_email = (titular_email or "").strip().lower()
        clean_hotel = sanitize_text(hotel_pickup, 200)
        clean_notes = sanitize_text(notes, 500)

        if not clean_name:
            raise ValueError("El nombre completo del titular es obligatorio.")
        if not clean_doc:
            raise ValueError("El documento de identidad (DNI o Pasaporte) es obligatorio.")
        if not clean_phone:
            raise ValueError("El número de teléfono o WhatsApp es obligatorio.")
        if not validate_email(clean_email):
            raise ValueError("El correo electrónico para el envío del voucher no es válido.")

        if not user_id:
            user = User.query.filter_by(email=clean_email).first()
            if user:
                user_id = user.id

        currency = (currency or "PEN").upper().strip()
        conv = CurrencyService.convert_from_pen(
            round(float(package.price) * travelers, 2),
            currency
        )
        rate = conv["rate"]

        unit_price_pen = float(package.price)
        subtotal_pen = round(unit_price_pen * travelers, 2)
        total_pen = subtotal_pen
        total_conv = conv["amount"]

        while True:
            ref_code = Booking.generate_reference()
            if not Booking.query.filter_by(reference_code=ref_code).first():
                break

        booking = Booking(
            reference_code=ref_code,
            user_id=user_id,
            package_id=package.id,
            booking_date=b_date,
            travelers=travelers,
            unit_price=unit_price_pen,
            subtotal=subtotal_pen,
            tax_amount=0.0,
            total_amount=total_pen,
            currency=currency,
            currency_rate=rate,
            total_currency=total_conv,
            titular_name=clean_name,
            titular_doc=clean_doc,
            titular_phone=clean_phone,
            titular_email=clean_email,
            hotel_pickup=clean_hotel or None,
            notes=clean_notes or None,
            status="pendiente"
        )

        db.session.add(booking)
        db.session.commit()

        log_security_event(
            "BOOKING_CREATED",
            user_id=user_id,
            email=clean_email,
            details=f"Reserva {ref_code} por {travelers} pax ({currency})"
        )

        result = booking.to_dict(include_pii=True)
        result["access_token"] = generate_booking_access_token(ref_code, clean_email)
        return result

    @staticmethod
    def get_booking_model(reference_code: str):
        return Booking.query.filter_by(reference_code=(reference_code or "").strip()).first()

    @staticmethod
    def get_booking_by_reference(reference_code: str, include_pii: bool = True) -> dict:
        booking = BookingService.get_booking_model(reference_code)
        if not booking:
            return None
        return booking.to_dict(include_pii=include_pii)

    @staticmethod
    def get_user_bookings(user_id: int, user_email: str = None) -> list:
        if not user_id and not user_email:
            return []
        if user_id and user_email:
            bookings = (
                Booking.query
                .filter((Booking.user_id == user_id) | (Booking.titular_email == user_email.strip().lower()))
                .order_by(Booking.created_at.desc())
                .all()
            )
        elif user_id:
            bookings = Booking.query.filter_by(user_id=user_id).order_by(Booking.created_at.desc()).all()
        else:
            bookings = Booking.query.filter_by(titular_email=user_email.strip().lower()).order_by(Booking.created_at.desc()).all()

        return [b.to_dict(include_pii=True) for b in bookings]

    @staticmethod
    def generate_whatsapp_url(reference_code: str, include_pii: bool = True) -> str:
        booking = Booking.query.filter_by(reference_code=(reference_code or "").strip()).first()
        if not booking:
            msg = "¡Hola Buganvilla Tours! Deseo consultar sobre mis reservas turísticas en Ica."
        else:
            pkg_name = booking.package.name if booking.package else "Tour Buganvilla"
            b_date = booking.booking_date.strftime("%d/%m/%Y")
            sym = CurrencyService.get_symbol(booking.currency)
            amt = booking.total_currency if booking.total_currency else booking.total_amount
            titular_line = f"*Titular:* {booking.titular_name} (Doc: {booking.titular_doc})\n" if include_pii else ""
            msg = (
                f"Hola Buganvilla Tours,\n"
                f"He realizado una reserva directa en su página web:\n\n"
                f"*Código de Reserva:* {booking.reference_code}\n"
                f"*Tour:* {pkg_name}\n"
                f"*Fecha:* {b_date}\n"
                f"*Pasajeros:* {booking.travelers} persona(s)\n"
                f"{titular_line}"
                f"*Total:* {sym} {amt:.2f} {booking.currency}\n"
                f"*Estado:* {booking.status.upper()}\n\n"
                f"Por favor confirmar los detalles del servicio y horario de recojo. Muchas gracias."
            )

        encoded_msg = urllib.parse.quote(msg)
        return f"https://wa.me/{Config.WHATSAPP_NUMBER}?text={encoded_msg}"
