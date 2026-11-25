import secrets
from flask import Blueprint, request, jsonify, g
from backend.config import Config
from backend.services.auth_service import (
    AuthService,
    AuthVerificationRequiredError,
    AccountLockedError,
)
from backend.security import (
    token_required,
    rate_limit,
    check_honeypot,
    verify_captcha_if_configured,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _attach_session_cookies(response, token: str):
    """Set HttpOnly JWT cookie and readable CSRF double-submit cookie."""
    max_age = Config.JWT_EXPIRATION_HOURS * 3600
    response.set_cookie(
        Config.COOKIE_NAME,
        value=token,
        max_age=max_age,
        httponly=True,
        secure=Config.COOKIE_SECURE,
        samesite="Lax",
        path="/",
    )
    csrf_token = secrets.token_urlsafe(24)
    response.set_cookie(
        Config.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=max_age,
        httponly=False,
        secure=Config.COOKIE_SECURE,
        samesite="Lax",
        path="/",
    )
    return response


def _clear_session_cookies(response):
    response.delete_cookie(Config.COOKIE_NAME, path="/")
    response.delete_cookie(Config.CSRF_COOKIE_NAME, path="/")
    return response


@auth_bp.route("/register", methods=["POST"])
@rate_limit(max_requests=10, window_seconds=60)
def register():
    data = request.get_json() or {}
    if not check_honeypot(data):
        return jsonify({"success": False, "error": "Solicitud rechazada por filtro anti-bots."}), 400
    if not verify_captcha_if_configured(data):
        return jsonify({"success": False, "error": "Verificación de seguridad Captcha fallida."}), 400

    try:
        res = AuthService.register(
            name=data.get("name", ""),
            email=data.get("email", ""),
            password=data.get("password", ""),
            phone=data.get("phone", ""),
            document_number=data.get("document_number", "")
        )
        return jsonify({
            "success": True,
            "message": res["message"],
            "data": res
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error interno al procesar el registro."}), 500


@auth_bp.route("/verify-code", methods=["POST"])
@rate_limit(max_requests=15, window_seconds=60)
def verify_code():
    data = request.get_json() or {}
    email = data.get("email", "").strip()
    code = data.get("code", "").strip()

    if not email or not code:
        return jsonify({"success": False, "error": "Debe proporcionar correo y código de verificación."}), 400

    try:
        res = AuthService.verify_code(email, code)
        resp = jsonify({
            "success": True,
            "message": res["message"],
            "data": res
        })
        if res.get("token"):
            _attach_session_cookies(resp, res["token"])
        return resp, 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error al verificar el código."}), 500


@auth_bp.route("/resend-code", methods=["POST"])
@rate_limit(max_requests=5, window_seconds=60)
def resend_code():
    data = request.get_json() or {}
    email = data.get("email", "").strip()
    purpose = data.get("purpose", "verify").strip()
    if not email:
        return jsonify({"success": False, "error": "Debe proporcionar su correo electrónico."}), 400

    try:
        res = AuthService.resend_code(email, purpose=purpose)
        return jsonify(res), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 429
    except Exception:
        return jsonify({"success": False, "error": "Error al reenviar el código."}), 500


@auth_bp.route("/login", methods=["POST"])
@rate_limit(max_requests=15, window_seconds=60)
def login():
    data = request.get_json() or {}
    if not check_honeypot(data):
        return jsonify({"success": False, "error": "Solicitud rechazada por filtro anti-bots."}), 400
    if not verify_captcha_if_configured(data):
        return jsonify({"success": False, "error": "Verificación de seguridad Captcha fallida."}), 400

    try:
        res = AuthService.login(
            email=data.get("email", ""),
            password=data.get("password", "")
        )
        if res.get("requires_2fa"):
            return jsonify({
                "success": True,
                "requires_2fa": True,
                "message": res["message"],
                "data": res
            }), 200

        resp = jsonify({
            "success": True,
            "message": "Inicio de sesión exitoso.",
            "data": res
        })
        if res.get("token"):
            _attach_session_cookies(resp, res["token"])
        return resp, 200
    except AuthVerificationRequiredError as e:
        return jsonify({
            "success": False,
            "requires_verification": True,
            "error": str(e)
        }), 403
    except AccountLockedError as e:
        return jsonify({
            "success": False,
            "account_locked": True,
            "error": str(e)
        }), 423
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 401
    except Exception:
        return jsonify({"success": False, "error": "Error interno al procesar el inicio de sesión."}), 500


@auth_bp.route("/verify-2fa", methods=["POST"])
@rate_limit(max_requests=15, window_seconds=60)
def verify_2fa():
    data = request.get_json() or {}
    challenge_token = data.get("challenge_token", "").strip()
    code = data.get("code", "").strip()

    if not challenge_token or not code:
        return jsonify({"success": False, "error": "Falta el token de desafío o código 2FA."}), 400

    try:
        res = AuthService.verify_2fa(challenge_token, code)
        resp = jsonify({
            "success": True,
            "message": res["message"],
            "data": res
        })
        if res.get("token"):
            _attach_session_cookies(resp, res["token"])
        return resp, 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 401
    except Exception:
        return jsonify({"success": False, "error": "Error al validar código 2FA."}), 500


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    AuthService.logout(
        jti=g.current_user.get("jti"),
        user_id=g.current_user.get("user_id"),
        email=g.current_user.get("email")
    )
    resp = jsonify({"success": True, "message": "Sesión cerrada correctamente."})
    _clear_session_cookies(resp)
    return resp, 200


@auth_bp.route("/logout-all", methods=["POST"])
@token_required
def logout_all():
    user_id = int(g.current_user.get("user_id") or g.current_user["sub"])
    count = AuthService.logout_all(user_id, email=g.current_user.get("email"))
    resp = jsonify({
        "success": True,
        "message": f"Se cerraron {count} sesión(es) activas en todos los dispositivos."
    })
    _clear_session_cookies(resp)
    return resp, 200


@auth_bp.route("/session-status", methods=["GET"])
@token_required
def session_status():
    status = AuthService.get_session_status(g.current_session)
    return jsonify({"success": True, "data": status}), 200


@auth_bp.route("/profile", methods=["GET"])
@token_required
def get_profile():
    try:
        user_id = int(g.current_user.get("user_id") or g.current_user["sub"])
        profile = AuthService.get_profile(user_id)
        return jsonify({"success": True, "data": profile}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception:
        return jsonify({"success": False, "error": "Error al recuperar perfil."}), 500


@auth_bp.route("/profile", methods=["PUT"])
@token_required
def update_profile():
    data = request.get_json() or {}
    try:
        user_id = int(g.current_user.get("user_id") or g.current_user["sub"])
        updated = AuthService.update_profile(user_id, data)
        return jsonify({
            "success": True,
            "message": "Perfil actualizado correctamente.",
            "data": updated
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error al actualizar perfil."}), 500


@auth_bp.route("/security-settings", methods=["PUT"])
@token_required
def update_security_settings():
    data = request.get_json() or {}
    try:
        user_id = int(g.current_user.get("user_id") or g.current_user["sub"])
        updated = AuthService.update_security_settings(
            user_id,
            data,
            current_jti=g.current_user.get("jti")
        )
        user_obj = updated.get("user") if isinstance(updated, dict) and "user" in updated else updated
        resp_payload = {
            "success": True,
            "message": "Configuración actualizada correctamente.",
            "data": user_obj
        }
        if isinstance(updated, dict) and updated.get("token"):
            resp_payload["token"] = updated["token"]
            resp_payload["idle_timeout_minutes"] = updated.get("idle_timeout_minutes")
        resp = jsonify(resp_payload)
        if isinstance(updated, dict) and updated.get("token"):
            _attach_session_cookies(resp, updated["token"])
        return resp, 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "Error al actualizar seguridad."}), 500


@auth_bp.route("/security-activity", methods=["GET"])
@token_required
def get_security_activity():
    user_id = int(g.current_user.get("user_id") or g.current_user["sub"])
    logs = AuthService.get_security_activity(user_id, limit=10)
    return jsonify({"success": True, "data": logs}), 200
