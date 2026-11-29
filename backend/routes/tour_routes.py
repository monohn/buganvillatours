from flask import Blueprint, request, jsonify
from backend.services.tour_service import TourService

tour_bp = Blueprint("tours", __name__, url_prefix="/api/tours")

@tour_bp.route("", methods=["GET"])
def list_tours():
    category = request.args.get("category")
    search = request.args.get("search")
    currency = request.args.get("currency", "PEN")
    tours = TourService.get_all_tours(category=category, search=search, currency=currency)
    return jsonify({
        "success": True,
        "count": len(tours),
        "currency": currency.upper(),
        "data": tours
    }), 200

@tour_bp.route("/<int:tour_id>", methods=["GET"])
def get_tour(tour_id):
    currency = request.args.get("currency", "PEN")
    tour = TourService.get_tour_by_id(tour_id, currency=currency)
    if not tour:
        return jsonify({"success": False, "error": "Tour no encontrado."}), 404
    return jsonify({"success": True, "data": tour}), 200

@tour_bp.route("/slug/<string:slug>", methods=["GET"])
def get_tour_by_slug(slug):
    currency = request.args.get("currency", "PEN")
    tour = TourService.get_tour_by_slug(slug, currency=currency)
    if not tour:
        return jsonify({"success": False, "error": "Tour no encontrado."}), 404
    return jsonify({"success": True, "data": tour}), 200

@tour_bp.route("/destinations", methods=["GET"])
def list_destinations():
    from backend.services.admin_service import AdminService
    destinations = AdminService.list_destinations(active_only=True)
    return jsonify({"success": True, "data": destinations}), 200
