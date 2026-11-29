from flask import Blueprint, request, jsonify, g
from backend.security import roles_required, rate_limit
from backend.services.admin_service import AdminService

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def _actor():
    uid = int(g.current_user.get("user_id") or g.current_user["sub"])
    email = g.current_user.get("email", "")
    return uid, email


@admin_bp.route("/overview", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def get_overview():
    return jsonify({"success": True, "data": AdminService.get_overview()}), 200


@admin_bp.route("/bookings", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def list_bookings():
    bookings = AdminService.list_all_bookings()
    return jsonify({"success": True, "count": len(bookings), "data": bookings}), 200


@admin_bp.route("/bookings/<string:reference_code>/status", methods=["PATCH"])
@roles_required("admin")
@rate_limit(max_requests=40, window_seconds=60)
def update_booking_status(reference_code):
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        updated = AdminService.update_booking_status(reference_code, data.get("status", ""), uid, email)
        return jsonify({"success": True, "message": "Estado actualizado.", "data": updated}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/packages", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def list_packages():
    pkgs = AdminService.list_all_packages()
    return jsonify({"success": True, "count": len(pkgs), "data": pkgs}), 200


@admin_bp.route("/packages", methods=["POST"])
@roles_required("admin")
@rate_limit(max_requests=30, window_seconds=60)
def create_package():
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        pkg = AdminService.create_package(data, uid, email)
        return jsonify({"success": True, "message": "Paquete creado correctamente.", "data": pkg}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/packages/<int:pkg_id>", methods=["PUT"])
@roles_required("admin")
@rate_limit(max_requests=40, window_seconds=60)
def update_package(pkg_id):
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        pkg = AdminService.update_package(pkg_id, data, uid, email)
        return jsonify({"success": True, "message": "Paquete actualizado correctamente.", "data": pkg}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/packages/<int:pkg_id>", methods=["DELETE"])
@roles_required("admin")
@rate_limit(max_requests=25, window_seconds=60)
def delete_package(pkg_id):
    uid, email = _actor()
    try:
        res = AdminService.delete_package(pkg_id, uid, email)
        return jsonify({"success": True, "data": res, "message": res["message"]}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@admin_bp.route("/users", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def list_users():
    users = AdminService.list_users()
    return jsonify({"success": True, "count": len(users), "data": users}), 200


@admin_bp.route("/admins", methods=["POST"])
@roles_required("admin")
@rate_limit(max_requests=15, window_seconds=60)
def create_admin_account():
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        created = AdminService.create_admin(data, uid, email)
        return jsonify({
            "success": True,
            "message": "Nuevo administrador creado correctamente.",
            "data": created
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/users/<int:user_id>", methods=["PATCH"])
@roles_required("admin")
@rate_limit(max_requests=30, window_seconds=60)
def update_user(user_id):
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        updated = AdminService.update_user(user_id, data, uid, email)
        return jsonify({"success": True, "message": "Usuario actualizado correctamente.", "data": updated}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/messages", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def list_messages():
    msgs = AdminService.list_messages()
    return jsonify({"success": True, "count": len(msgs), "data": msgs}), 200


@admin_bp.route("/messages/<int:msg_id>", methods=["PATCH"])
@roles_required("admin")
@rate_limit(max_requests=40, window_seconds=60)
def update_message(msg_id):
    data = request.get_json() or {}
    try:
        updated = AdminService.update_message_status(msg_id, data.get("status", "atendido"))
        return jsonify({"success": True, "data": updated}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@admin_bp.route("/destinations", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def list_destinations():
    dests = AdminService.list_destinations(active_only=False)
    return jsonify({"success": True, "count": len(dests), "data": dests}), 200


@admin_bp.route("/destinations", methods=["POST"])
@roles_required("admin")
@rate_limit(max_requests=30, window_seconds=60)
def create_destination():
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        dest = AdminService.create_destination(data, uid, email)
        return jsonify({"success": True, "message": "Destino agregado correctamente.", "data": dest}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/destinations/<int:dest_id>", methods=["PUT"])
@roles_required("admin")
@rate_limit(max_requests=40, window_seconds=60)
def update_destination(dest_id):
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        dest = AdminService.update_destination(dest_id, data, uid, email)
        return jsonify({"success": True, "message": "Destino actualizado correctamente.", "data": dest}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route("/destinations/<int:dest_id>", methods=["DELETE"])
@roles_required("admin")
@rate_limit(max_requests=25, window_seconds=60)
def delete_destination(dest_id):
    uid, email = _actor()
    try:
        res = AdminService.delete_destination(dest_id, uid, email)
        return jsonify({"success": True, "data": res, "message": res["message"]}), 200
    except LookupError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@admin_bp.route("/site-content", methods=["GET"])
@roles_required("admin")
@rate_limit(max_requests=60, window_seconds=60)
def get_admin_site_content():
    return jsonify({"success": True, "data": AdminService.get_site_content()}), 200


@admin_bp.route("/site-content", methods=["PUT"])
@roles_required("admin")
@rate_limit(max_requests=30, window_seconds=60)
def update_admin_site_content():
    data = request.get_json() or {}
    uid, email = _actor()
    try:
        updated = AdminService.update_site_content(data, uid, email)
        return jsonify({"success": True, "message": "Contenido del sitio actualizado.", "data": updated}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
