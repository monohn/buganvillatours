import urllib.parse
from datetime import datetime, date
from backend.models import db, Booking, Payment, TourPackage, User
from backend.services.currency_service import CurrencyService
from backend.services.email_service import EmailService
from backend.config import Config
from backend.time_utils import today_lima, format_lima_datetime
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

        if b_date < today_lima():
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
            raise ValueError("El número de teléfono de contacto es obligatorio.")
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
    def sync_automatic_statuses() -> int:
        """Automatically mark past confirmed tours as 'completada' using Lima, Peru date."""
        lima_today = today_lima()
        past_confirmed = (
            Booking.query
            .filter(Booking.status == "confirmada", Booking.booking_date < lima_today)
            .all()
        )
        if not past_confirmed:
            return 0
        for bk in past_confirmed:
            bk.status = "completada"
        db.session.commit()
        return len(past_confirmed)

    @staticmethod
    def get_user_bookings(user_id: int, user_email: str = None) -> list:
        BookingService.sync_automatic_statuses()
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

    @staticmethod
    def _verify_owner_or_staff(booking: Booking, actor_user_id: int, actor_email: str, actor_role: str):
        role = (actor_role or "").lower()
        if role in ("admin", "operador"):
            return True
        if booking.user_id and actor_user_id and booking.user_id == actor_user_id:
            return True
        if booking.titular_email and actor_email and booking.titular_email.lower() == actor_email.strip().lower():
            return True
        raise PermissionError("No tienes permiso para modificar o eliminar esta reserva.")

    @staticmethod
    def update_booking(reference_code: str, data: dict, actor_user_id: int, actor_email: str, actor_role: str = "cliente") -> dict:
        booking = Booking.query.filter_by(reference_code=(reference_code or "").strip()).first()
        if not booking:
            raise LookupError("Reserva no encontrada.")

        BookingService._verify_owner_or_staff(booking, actor_user_id, actor_email, actor_role)

        if booking.status == "cancelada":
            raise ValueError("No se puede editar una reserva cancelada.")

        # 1. Optional tour package change
        package = booking.package
        if "package_id" in data and data["package_id"]:
            new_pkg = TourPackage.query.filter_by(id=int(data["package_id"]), is_active=True).first()
            if not new_pkg:
                raise ValueError("El paquete turístico seleccionado no existe.")
            package = new_pkg
            booking.package_id = new_pkg.id

        # 2. Date validation
        if "booking_date" in data and data["booking_date"]:
            try:
                b_date = datetime.strptime(str(data["booking_date"]).strip(), "%Y-%m-%d").date()
            except ValueError:
                raise ValueError("Formato de fecha inválido. Usa AAAA-MM-DD.")
            if b_date < today_lima():
                raise ValueError("La fecha del tour no puede ser anterior a hoy.")
            booking.booking_date = b_date

        # 3. Travelers & capacity
        if "travelers" in data and data["travelers"] is not None:
            pax = int(data["travelers"])
            max_cap = package.max_capacity if package else 20
            if pax < 1 or pax > max_cap:
                raise ValueError(f"La cantidad de viajeros debe estar entre 1 y {max_cap}.")
            booking.travelers = pax

        # 4. Currency & totals recalculation (ceiling rounding)
        currency = (data.get("currency") or booking.currency or "PEN").upper().strip()
        if currency not in CurrencyService.EXCHANGE_RATES:
            currency = "PEN"

        unit_price_pen = float(package.price) if package else float(booking.unit_price)
        subtotal_pen = round(unit_price_pen * booking.travelers, 2)
        conv = CurrencyService.convert_from_pen(subtotal_pen, currency)

        booking.unit_price = unit_price_pen
        booking.subtotal = subtotal_pen
        booking.total_amount = subtotal_pen
        booking.currency = conv["currency"]
        booking.currency_rate = conv["rate"]
        booking.total_currency = conv["amount"]

        # 5. Traveler & pickup sub-options
        if "titular_name" in data and sanitize_text(data["titular_name"], 120):
            booking.titular_name = sanitize_text(data["titular_name"], 120)
        if "titular_doc" in data and sanitize_text(data["titular_doc"], 30):
            booking.titular_doc = sanitize_text(data["titular_doc"], 30)
        if "titular_phone" in data and sanitize_text(data["titular_phone"], 30):
            booking.titular_phone = sanitize_text(data["titular_phone"], 30)
        if "titular_email" in data and data["titular_email"]:
            clean_em = str(data["titular_email"]).strip().lower()
            if not validate_email(clean_em):
                raise ValueError("Correo del titular inválido.")
            booking.titular_email = clean_em
        if "hotel_pickup" in data:
            booking.hotel_pickup = sanitize_text(data["hotel_pickup"], 200) or None
        if "notes" in data:
            booking.notes = sanitize_text(data["notes"], 500) or None

        db.session.commit()
        log_security_event(
            "BOOKING_UPDATED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Reserva {booking.reference_code} actualizada ({booking.travelers} pax, {booking.booking_date}, {booking.currency})"
        )
        return booking.to_dict(include_pii=True)

    @staticmethod
    def delete_booking(reference_code: str, actor_user_id: int, actor_email: str, actor_role: str = "cliente") -> dict:
        booking = Booking.query.filter_by(reference_code=(reference_code or "").strip()).first()
        if not booking:
            raise LookupError("Reserva no encontrada.")

        BookingService._verify_owner_or_staff(booking, actor_user_id, actor_email, actor_role)
        ref = booking.reference_code
        db.session.delete(booking)
        db.session.commit()

        log_security_event(
            "BOOKING_DELETED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Reserva {ref} eliminada permanentemente de la BD"
        )
        return {"deleted": True, "reference_code": ref}

    @staticmethod
    def collect_booking_recipients(booking: Booking) -> list:
        """Collect unique lowercase email recipients associated with a booking."""
        recipients = []
        if booking.titular_email:
            em = booking.titular_email.strip().lower()
            if em:
                recipients.append(em)
        if booking.user and booking.user.email:
            acct_email = booking.user.email.strip().lower()
            if acct_email and acct_email not in recipients:
                recipients.append(acct_email)
        return recipients

    @staticmethod
    def send_cancellation_confirmation(booking: Booking, cancelled_by: str = "cliente") -> tuple[bool, str]:
        """Dispatch minimalist branded cancellation email for a booking or purchased package."""
        recipients = BookingService.collect_booking_recipients(booking)
        if not recipients:
            return False, ""

        sym = CurrencyService.get_symbol(booking.currency)
        amt = booking.total_currency if booking.total_currency else booking.total_amount
        completed_pay = (
            Payment.query
            .filter_by(booking_id=booking.id, status="completado")
            .order_by(Payment.id.desc())
            .first()
        )
        if completed_pay:
            pay_sym = CurrencyService.get_symbol(completed_pay.currency)
            payment_summary = f"{completed_pay.method.upper()} · {pay_sym} {completed_pay.amount:.2f} (Op: {completed_pay.transaction_code or '--'})"
        else:
            payment_summary = "Reserva sin pago registrado"

        payload = {
            "reference_code": booking.reference_code,
            "titular_name": booking.titular_name,
            "package_name": booking.package.name if booking.package else "Experiencia Buganvilla",
            "booking_date": booking.booking_date.strftime("%d/%m/%Y") if booking.booking_date else "--",
            "travelers": booking.travelers,
            "total_formatted": f"{sym} {amt:.2f}",
            "payment_summary": payment_summary,
            "cancelled_at": format_lima_datetime(),
            "cancelled_by": cancelled_by,
        }

        emailed = False
        for rcpt in recipients:
            if EmailService.send_cancellation_email(rcpt, payload):
                emailed = True
        return emailed, recipients[0]

    @staticmethod
    def cancel_booking(reference_code: str, actor_user_id: int, actor_email: str, actor_role: str = "cliente") -> dict:
        booking = Booking.query.filter_by(reference_code=(reference_code or "").strip()).first()
        if not booking:
            raise LookupError("Reserva no encontrada.")

        BookingService._verify_owner_or_staff(booking, actor_user_id, actor_email, actor_role)
        if booking.status == "completada":
            raise ValueError("No se puede cancelar una experiencia que ya fue completada.")
        already_cancelled = (booking.status == "cancelada")
        booking.status = "cancelada"
        db.session.commit()

        log_security_event(
            "BOOKING_CANCELLED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Reserva {booking.reference_code} cancelada automáticamente"
        )
        result = booking.to_dict(include_pii=True)
        if not already_cancelled:
            actor_kind = "admin" if (actor_role or "").lower() in ("admin", "operador") else "cliente"
            emailed, target = BookingService.send_cancellation_confirmation(booking, cancelled_by=actor_kind)
            result["cancellation_emailed"] = emailed
            result["cancellation_email_target"] = target
        else:
            result["cancellation_emailed"] = False
            result["cancellation_email_target"] = booking.titular_email or ""
        return result
