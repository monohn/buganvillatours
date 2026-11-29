from flask import Blueprint, request, jsonify, g
from backend.services.booking_service import BookingService
from backend.security import (
    token_required,
    token_optional,
    rate_limit,
    verify_booking_access_token,
)

booking_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


def _can_access_booking(booking_model) -> bool:
    """Verify caller either owns the booking (JWT), is staff, or holds valid HMAC access_token."""
    if not booking_model:
        return False

    if g.current_user:
        role = (g.current_user.get("role") or "").lower()
        uid = int(g.current_user.get("user_id") or g.current_user["sub"])
        u_email = (g.current_user.get("email") or "").strip().lower()
        if role in ("admin", "operador"):
            return True
        if booking_model.user_id and booking_model.user_id == uid:
            return True
        if booking_model.titular_email and booking_model.titular_email.lower() == u_email:
            return True

    provided = request.args.get("access_token") or request.headers.get("X-Booking-Token") or ""
    if verify_booking_access_token(booking_model.reference_code, booking_model.titular_email, provided):
        return True

    return False


@booking_bp.route("", methods=["POST"])
@rate_limit(max_requests=20, window_seconds=60)
@token_optional
def create_booking():
    data = request.get_json() or {}
    user_id = int(g.current_user.get("user_id") or g.current_user["sub"]) if g.current_user else None

    try:
        booking = BookingService.create_booking(
            package_id=data.get("package_id"),
            booking_date_str=data.get("booking_date", ""),
            travelers=data.get("travelers", 1),
            titular_name=data.get("titular_name", ""),
            titular_doc=data.get("titular_doc", ""),
            titular_phone=data.get("titular_phone", ""),
            titular_email=data.get("titular_email", ""),
            hotel_pickup=data.get("hotel_pickup", ""),
            notes=data.get("notes", ""),
            user_id=user_id,
            currency=data.get("currency", "PEN")
        )
        return jsonify({
            "success": True,
            "message": "Reserva creada exitosamente. Proceda con el pago para su confirmación.",
            "data": booking
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error interno al procesar la reserva."}), 500


@booking_bp.route("/<string:reference_code>", methods=["GET"])
@rate_limit(max_requests=30, window_seconds=60)
@token_optional
def get_booking(reference_code):
    booking_model = BookingService.get_booking_model(reference_code)
    if not booking_model:
        return jsonify({"success": False, "error": "Reserva no encontrada."}), 404

    if not _can_access_booking(booking_model):
        return jsonify({
            "success": False,
            "error": "Acceso denegado. Inicia sesión o proporciona el token de verificación de la reserva."
        }), 403

    return jsonify({"success": True, "data": booking_model.to_dict(include_pii=True)}), 200


@booking_bp.route("/my-bookings", methods=["GET"])
@token_required
def my_bookings():
    """Strictly returns bookings belonging to the authenticated user (prevents IDOR leaks)."""
    user_id = int(g.current_user.get("user_id") or g.current_user["sub"])
    user_email = g.current_user.get("email")

    bookings = BookingService.get_user_bookings(user_id=user_id, user_email=user_email)
    return jsonify({
        "success": True,
        "count": len(bookings),
        "data": bookings
    }), 200


@booking_bp.route("/<string:reference_code>", methods=["PUT"])
@rate_limit(max_requests=25, window_seconds=60)
@token_required
def update_booking(reference_code):
    data = request.get_json() or {}
    uid = int(g.current_user.get("user_id") or g.current_user["sub"])
    email = g.current_user.get("email", "")
    role = g.current_user.get("role", "cliente")
    try:
        updated = BookingService.update_booking(reference_code, data, uid, email, role)
        return jsonify({
            "success": True,
            "message": "Reserva actualizada correctamente.",
            "data": updated
        }), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except PermissionError as e:
        return jsonify({"success": False, "error": str(e)}), 403
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error al actualizar la reserva."}), 500


@booking_bp.route("/<string:reference_code>/cancel", methods=["POST"])
@rate_limit(max_requests=25, window_seconds=60)
@token_required
def cancel_booking(reference_code):
    uid = int(g.current_user.get("user_id") or g.current_user["sub"])
    email = g.current_user.get("email", "")
    role = g.current_user.get("role", "cliente")
    try:
        updated = BookingService.cancel_booking(reference_code, uid, email, role)
        return jsonify({
            "success": True,
            "message": "Reserva cancelada correctamente.",
            "data": updated
        }), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except PermissionError as e:
        return jsonify({"success": False, "error": str(e)}), 403
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "No se pudo cancelar la reserva."}), 500


@booking_bp.route("/<string:reference_code>", methods=["DELETE"])
@rate_limit(max_requests=25, window_seconds=60)
@token_required
def delete_booking(reference_code):
    uid = int(g.current_user.get("user_id") or g.current_user["sub"])
    email = g.current_user.get("email", "")
    role = g.current_user.get("role", "cliente")
    try:
        res = BookingService.delete_booking(reference_code, uid, email, role)
        return jsonify({
            "success": True,
            "message": "Reserva eliminada de tu historial.",
            "data": res
        }), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except PermissionError as e:
        return jsonify({"success": False, "error": str(e)}), 403
    except Exception:
        return jsonify({"success": False, "error": "Error al eliminar la reserva."}), 500


@booking_bp.route("/<string:reference_code>/whatsapp", methods=["GET"])
@token_optional
def get_whatsapp_url(reference_code):
    booking_model = BookingService.get_booking_model(reference_code)
    include_pii = _can_access_booking(booking_model)
    url = BookingService.generate_whatsapp_url(reference_code, include_pii=include_pii)
    return jsonify({
        "success": True,
        "whatsapp_url": url
    }), 200
