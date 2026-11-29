import os
from pathlib import Path
from flask import Flask, send_from_directory, jsonify, request
from flask_cors import CORS
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix

from backend.config import Config
from backend.models import db, User
from backend.services.tour_service import TourService

# Blueprints
from backend.routes.auth_routes import auth_bp
from backend.routes.tour_routes import tour_bp
from backend.routes.booking_routes import booking_bp
from backend.routes.payment_routes import payment_bp
from backend.routes.contact_routes import contact_bp
from backend.routes.info_routes import info_bp
from backend.routes.admin_routes import admin_bp

ROOT_DIR = Path(__file__).resolve().parent.parent


def _ensure_user_security_columns():
    """Safely migrate legacy local SQLite `users` columns (not needed on fresh Supabase PostgreSQL)."""
    if db.engine.dialect.name != "sqlite":
        return
    inspector_rows = db.session.execute(text("PRAGMA table_info(users)")).fetchall()
    existing_cols = {row[1] for row in inspector_rows}
    migrations = {
        "verification_code_hash": "VARCHAR(128)",
        "otp_attempts": "INTEGER DEFAULT 0",
        "last_otp_sent_at": "DATETIME",
        "two_factor_enabled": "BOOLEAN DEFAULT 0",
        "avatar_url": "TEXT",
        "theme_preference": "VARCHAR(20) DEFAULT 'light'",
        "failed_login_attempts": "INTEGER DEFAULT 0",
        "locked_until": "DATETIME",
        "last_login_ip": "VARCHAR(64)",
        "last_login_at": "DATETIME",
        "reset_token_hash": "VARCHAR(128)",
        "reset_token_expires_at": "DATETIME",
        "last_reset_sent_at": "DATETIME",
    }
    for col, col_type in migrations.items():
        if col not in existing_cols:
            db.session.execute(text(f"ALTER TABLE users ADD COLUMN {col} {col_type}"))
    db.session.commit()


def create_app():
    if Config.PRODUCTION:
        if "buganvilla-tours-secret-key" in Config.SECRET_KEY or "9988" in Config.JWT_SECRET_KEY:
            print("⚠️ [SECURITY WARNING] Estás ejecutando con PRODUCTION=true usando claves por defecto. Configura SECRET_KEY y JWT_SECRET_KEY en variables de entorno.")

    app = Flask(
        __name__,
        static_folder=str(ROOT_DIR),
        static_url_path=""
    )
    app.config.from_object(Config)

    # Trust Render / Reverse Proxy HTTPS & IP headers
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Strict CORS (explicit origins + credential support for HttpOnly session cookies)
    CORS(
        app,
        resources={r"/api/*": {"origins": Config.CORS_ORIGINS}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token", "X-Booking-Token"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # Initialize Database
    db.init_app(app)

    # Register API Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(tour_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(info_bp)
    app.register_blueprint(admin_bp)

    # Production Security HTTP Headers
    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "0"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=(), payment=()"

        connect_sources = "'self' https://challenges.cloudflare.com"
        if not Config.PRODUCTION:
            connect_sources += " http://127.0.0.1:5000 http://localhost:5000 http://127.0.0.1:5050 http://localhost:5050"

        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' https: data:; "
            f"connect-src {connect_sources}; "
            "frame-ancestors 'none'; "
            "object-src 'none'; "
            "base-uri 'self';"
        )
        response.headers["Content-Security-Policy"] = csp

        if Config.PRODUCTION or request.is_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        if request.path.startswith(("/api/auth/", "/api/bookings/", "/api/payments/", "/api/admin/")):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"

        return response

    # Health check (used by Render healthCheckPath)
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "online",
            "service": "Buganvilla Tours API",
            "version": "1.1.0-secure",
            "database": db.engine.dialect.name,
            "currency": "PEN (S/.)",
            "company": Config.COMPANY_NAME
        }), 200

    # Serve Frontend SPA
    @app.route("/", methods=["GET"])
    def serve_index():
        return send_from_directory(str(ROOT_DIR), "index.html")

    @app.errorhandler(404)
    def handle_404(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Endpoint de API no encontrado."}), 404
        return send_from_directory(str(ROOT_DIR), "index.html")

    @app.errorhandler(413)
    def handle_413(e):
        return jsonify({"success": False, "error": "La solicitud excede el tamaño máximo permitido (1 MB)."}), 413

    @app.errorhandler(500)
    def handle_500(e):
        return jsonify({"success": False, "error": "Error interno del servidor."}), 500

    # Setup database tables and seed data
    with app.app_context():
        db.create_all()
        _ensure_user_security_columns()
        TourService.seed_tours()
        from backend.services.admin_service import AdminService
        AdminService.seed_destinations()

        # Seed demo verified client user if not exists
        demo = User.query.filter_by(email="diego@ejemplo.com").first()
        if not demo:
            demo_user = User(
                name="Diego Mucha",
                email="diego@ejemplo.com",
                phone="+51 956 789 012",
                document_type="DNI",
                document_number="74829103",
                role="cliente",
                is_active=True,
                is_verified=True,
                two_factor_enabled=False,
            )
            demo_user.set_password("diego123")
            db.session.add(demo_user)
            db.session.commit()
        elif not demo.is_verified:
            demo.is_verified = True
            db.session.commit()

        # Seed bootstrap admin account (enforces 2FA + 15-min idle timeout)
        admin_acc = User.query.filter_by(email=Config.ADMIN_EMAIL).first()
        if not admin_acc:
            admin_acc = User(
                name=Config.ADMIN_NAME,
                email=Config.ADMIN_EMAIL,
                phone=Config.WHATSAPP_DISPLAY,
                document_type="DNI",
                document_number="00000001",
                role="admin",
                is_active=True,
                is_verified=True,
                two_factor_enabled=True,
            )
            admin_acc.set_password(Config.ADMIN_PASSWORD)
            db.session.add(admin_acc)
            db.session.commit()

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", 5050))
    print(f"🚀 Servidor Buganvilla Tours (Hardened) corriendo en http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
