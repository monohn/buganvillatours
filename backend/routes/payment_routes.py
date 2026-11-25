from flask import Blueprint, request, jsonify, g
from backend.services.payment_service import PaymentService
from backend.models import Booking, Payment
from backend.security import (
    rate_limit,
    token_optional,
    verify_booking_access_token,
    log_security_event,
)

payment_bp = Blueprint("payments", __name__, url_prefix="/api/payments")


def _authorize_booking_payment(booking: Booking, data: dict = None) -> bool:
    if not booking:
        return False
    data = data or {}

    if g.current_user:
        role = (g.current_user.get("role") or "").lower()
        uid = int(g.current_user.get("user_id") or g.current_user["sub"])
        u_email = (g.current_user.get("email") or "").strip().lower()
        if role in ("admin", "operador"):
            return True
        if booking.user_id and booking.user_id == uid:
            return True
        if booking.titular_email and booking.titular_email.lower() == u_email:
            return True

    provided = (
        data.get("access_token")
        or request.args.get("access_token")
        or request.headers.get("X-Booking-Token")
        or ""
    )
    return verify_booking_access_token(booking.reference_code, booking.titular_email, provided)


@payment_bp.route("/process", methods=["POST"])
@rate_limit(max_requests=15, window_seconds=60)
@token_optional
def process_payment():
    data = request.get_json() or {}
    ref_code = data.get("reference_code", "").strip()
    method = data.get("method", "").strip().lower()

    if not ref_code:
        return jsonify({"success": False, "error": "Debe especificar el código de reserva (reference_code)."}), 400
    if not method:
        return jsonify({"success": False, "error": "Debe seleccionar un método de pago ('yape', 'plin', 'tarjeta', 'paypal', 'transferencia')."}), 400

    booking = Booking.query.filter_by(reference_code=ref_code).first()
    if not booking:
        return jsonify({"success": False, "error": f"No se encontró la reserva con código {ref_code}."}), 404

    if not _authorize_booking_payment(booking, data):
        return jsonify({
            "success": False,
            "error": "No autorizado para procesar el pago de esta reserva."
        }), 403

    try:
        voucher_result = PaymentService.process_payment(
            reference_code=ref_code,
            method=method,
            payment_data=data
        )
        log_security_event(
            "PAYMENT_PROCESSED",
            user_id=g.current_user.get("user_id") if g.current_user else booking.user_id,
            email=booking.titular_email,
            details=f"Pago {method.upper()} en reserva {ref_code}"
        )
        return jsonify(voucher_result), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error interno al procesar el pago."}), 500


@payment_bp.route("/voucher/<string:reference_code>", methods=["GET"])
@rate_limit(max_requests=25, window_seconds=60)
@token_optional
def get_voucher(reference_code):
    booking = Booking.query.filter_by(reference_code=reference_code.strip()).first()
    if not booking:
        return jsonify({"success": False, "error": "Reserva no encontrada."}), 404

    if not _authorize_booking_payment(booking):
        return jsonify({
            "success": False,
            "error": "Acceso denegado al voucher. Inicia sesión o incluye el token de acceso de tu reserva."
        }), 403

    payment = Payment.query.filter_by(booking_id=booking.id, status="completado").first()
    if not payment:
        payment = Payment(
            booking_id=booking.id,
            method="pendiente",
            amount=booking.total_amount,
            currency="PEN",
            approval_code="EN ESPERA",
            transaction_code="PENDIENTE",
            status="pendiente"
        )

    res = PaymentService.generate_voucher_response(booking, payment)
    return jsonify(res), 200
