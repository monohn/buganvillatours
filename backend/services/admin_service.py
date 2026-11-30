import json
import re
from datetime import datetime
from sqlalchemy import func
from backend.config import Config
from backend.models import db, User, TourPackage, Booking, Payment, ContactMessage, SiteConfig, Destination
from backend.security import sanitize_text, log_security_event, validate_email, validate_password_strength
from backend.services.booking_service import BookingService
from backend.time_utils import now_lima


INITIAL_DESTINATIONS = [
    {
        "slug": "huacachina",
        "name": "Oasis de Huacachina",
        "tag": "Ica · Desierto",
        "description": "El único oasis natural de América entre dunas doradas, perfecto para buggies y sandboarding.",
        "image_url": "frontend/images/hero-huacachina.jpg",
        "filter_key": "huacachina",
        "display_order": 1,
    },
    {
        "slug": "paracas",
        "name": "Islas Ballestas & Paracas",
        "tag": "Pisco · Océano",
        "description": "Navegación en deslizadores para avistar lobos marinos, pingüinos de Humboldt y fauna costera.",
        "image_url": "frontend/images/islas-ballestas.jpg",
        "filter_key": "paracas",
        "display_order": 2,
    },
    {
        "slug": "cachiche",
        "name": "Brujas de Cachiche",
        "tag": "Ica · Misticismo",
        "description": "Tierra de brujas, la enigmática Palmera de las 7 Cabezas y secretos tradicionales de la campiña.",
        "image_url": "frontend/images/palmera-siete-cabezas.jpg",
        "filter_key": "ica",
        "display_order": 3,
    },
    {
        "slug": "nasca",
        "name": "Líneas de Nasca",
        "tag": "Nasca · Arqueología",
        "description": "Sobrevuelos en avionetas Cessna para admirar el Colibrí, el Mono y la Araña desde el cielo.",
        "image_url": "frontend/images/lineas-nasca.jpg",
        "filter_key": "nasca",
        "display_order": 4,
    },
    {
        "slug": "playas-paracas",
        "name": "Playa Roja & La Mina",
        "tag": "Reserva Nacional",
        "description": "Aguas turquesas y contrastes únicos de arena roja donde el desierto se funde con el Pacífico.",
        "image_url": "frontend/images/paracas-playa-roja.jpg",
        "filter_key": "paracas",
        "display_order": 5,
    },
    {
        "slug": "canon-perdidos",
        "name": "Cañón de los Perdidos",
        "tag": "Ocucaje · Expedición",
        "description": "Aventura 4x4 hacia profundas grietas paleontológicas milenarias en el corazón de Ocucaje.",
        "image_url": "frontend/images/canon-perdidos.jpg",
        "filter_key": "ica",
        "display_order": 6,
    },
]


DEFAULT_SITE_CONTENT = {
    "promo_banner_enabled": "false",
    "promo_banner_text": "Salidas diarias garantizadas en Ica, Huacachina, Paracas y Nasca.",
    "hero_title": "Vive la magia entre el <i>desierto</i> y el <i>mar</i> de Ica",
    "hero_subtitle": "Expediciones exclusivas y salidas diarias a Huacachina, Paracas y Nasca. Descubre la calidez del sur con Buganvilla Tours.",
    "hero_cta_primary": "Planificar mi Salida",
    "hero_cta_secondary": "Ver Experiencias UTV",
    "show_section_experiencias": "true",
    "show_section_destinos": "true",
    "show_section_paquetes": "true",
    "show_section_institucional": "true",
    "show_section_contacto": "true",
    "show_whatsapp_float": "true",
    "company_address": Config.COMPANY_ADDRESS,
    "company_phone": f"{Config.YAPE_NUMBER} · Central: (056) 234-567",
    "company_whatsapp_raw": Config.WHATSAPP_NUMBER,
    "company_email": f"{Config.COMPANY_EMAIL} · contacto@buganvillatours.com.pe",
    "yape_number": "956 623 396",
    "company_mision": (
        "Somos una empresa que brinda un servicio personalizado, innovador y especializado, "
        "que hacemos realidad los sueños de nuestros clientes, generando una experiencia única, "
        "siendo responsables con nuestro entorno natural. Ser líderes en atención y satisfacción "
        "de nuestros clientes, aportando valor a la Región y extendiendo nuestros servicios a nivel "
        "nacional e internacional."
    ),
    "company_vision": (
        "Consolidarnos como el tour operador líder y referente indiscutible de turismo receptivo "
        "y de aventura en Ica, Paracas, Nasca y Chincha; reconocidos por la excelencia, seguridad "
        "y calidez humana de nuestras experiencias, promoviendo el turismo sostenible y el desarrollo "
        "económico y cultural de nuestra región."
    ),
}

BOOL_KEYS = {
    "promo_banner_enabled",
    "show_section_experiencias",
    "show_section_destinos",
    "show_section_paquetes",
    "show_section_institucional",
    "show_section_contacto",
    "show_whatsapp_float",
}


def _slugify(text: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9\s-]", "", (text or "").lower())
    clean = re.sub(r"[\s_-]+", "-", clean).strip("-")
    return clean or f"tour-{int(datetime.utcnow().timestamp())}"


def _sanitize_hero_title(raw: str) -> str:
    """Allow plain text plus safe <i>...</i> emphasis tags only."""
    cleaned = sanitize_text(raw, 220)
    return cleaned


class AdminService:
    @staticmethod
    def get_site_content() -> dict:
        merged = dict(DEFAULT_SITE_CONTENT)
        rows = SiteConfig.query.all()
        for row in rows:
            if row.key in merged:
                merged[row.key] = row.value
        return merged

    @staticmethod
    def update_site_content(data: dict, actor_user_id: int, actor_email: str) -> dict:
        if not isinstance(data, dict):
            raise ValueError("Datos de contenido inválidos.")

        updated_keys = []
        for key, default_val in DEFAULT_SITE_CONTENT.items():
            if key not in data:
                continue
            raw_val = data[key]
            if key in BOOL_KEYS:
                if isinstance(raw_val, bool):
                    clean_val = "true" if raw_val else "false"
                else:
                    clean_val = "true" if str(raw_val).strip().lower() in ("true", "1", "yes", "si") else "false"
            elif key == "company_whatsapp_raw":
                clean_val = re.sub(r"[^\d]", "", str(raw_val or ""))[:20] or default_val
            elif key == "hero_title":
                # Preserve optional <i> italic highlights without allowing arbitrary scripts
                tmp = str(raw_val or "").strip()[:240]
                tmp = re.sub(r"<\s*(?!/?i\b)[^>]*>", "", tmp, flags=re.IGNORECASE)
                clean_val = tmp or default_val
            else:
                max_len = 800 if key in ("company_mision", "company_vision") else 280
                clean_val = sanitize_text(str(raw_val or ""), max_len)

            row = SiteConfig.query.filter_by(key=key).first()
            if not row:
                row = SiteConfig(key=key, value=clean_val)
                db.session.add(row)
            else:
                row.value = clean_val
            updated_keys.append(key)

        db.session.commit()
        log_security_event(
            "ADMIN_SITE_CONTENT_UPDATED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Campos actualizados: {', '.join(updated_keys[:10])}",
        )
        return AdminService.get_site_content()

    @staticmethod
    def get_overview() -> dict:
        BookingService.sync_automatic_statuses()
        all_bookings = Booking.query.order_by(Booking.created_at.desc()).all()
        confirmed_revenue_pen = round(
            sum(float(b.total_amount or 0) for b in all_bookings if b.status in ("confirmada", "completada")),
            2,
        )
        total_bookings = len(all_bookings)
        status_counts = {
            "pendiente": sum(1 for b in all_bookings if b.status == "pendiente"),
            "confirmada": sum(1 for b in all_bookings if b.status == "confirmada"),
            "completada": sum(1 for b in all_bookings if b.status == "completada"),
            "cancelada": sum(1 for b in all_bookings if b.status == "cancelada"),
        }
        active_bookings = status_counts["pendiente"] + status_counts["confirmada"]

        total_users = User.query.count()
        active_tours = TourPackage.query.filter_by(is_active=True).count()
        total_tours = TourPackage.query.count()
        active_destinations = Destination.query.filter_by(is_active=True).count()
        unread_messages = ContactMessage.query.filter_by(status="nuevo").count()

        payments = Payment.query.filter_by(status="completado").all()
        method_counts = {}
        method_amounts = {}
        for p in payments:
            m = (p.method or "otro").lower()
            method_counts[m] = method_counts.get(m, 0) + 1
            method_amounts[m] = round(method_amounts.get(m, 0.0) + float(p.amount or 0), 2)
        yape_pct = round((method_counts.get("yape", 0) / len(payments)) * 100) if payments else 0
        payment_breakdown = [
            {
                "method": m.upper(),
                "count": cnt,
                "amount": method_amounts.get(m, 0.0),
                "pct": round((cnt / len(payments)) * 100) if payments else 0,
            }
            for m, cnt in sorted(method_counts.items(), key=lambda x: -x[1])
        ]

        # Group confirmed/completed revenue by month (YYYY-MM) in Lima time
        month_totals = {}
        for b in all_bookings:
            if b.status not in ("confirmada", "completada"):
                continue
            dt = b.created_at or now_lima()
            label = dt.strftime("%Y-%m")
            month_totals[label] = round(month_totals.get(label, 0.0) + float(b.total_amount or 0), 2)

        monthly_series = [
            {"month": k, "total_pen": v}
            for k, v in sorted(month_totals.items())[-6:]
        ]

        recent_bookings = [b.to_dict(include_pii=True) for b in all_bookings[:5]]

        return {
            "confirmed_revenue_pen": confirmed_revenue_pen,
            "total_bookings": total_bookings,
            "active_bookings": active_bookings,
            "pending_bookings": status_counts["pendiente"],
            "confirmed_bookings": status_counts["confirmada"],
            "status_counts": status_counts,
            "total_users": total_users,
            "active_tours": active_tours,
            "total_tours": total_tours,
            "active_destinations": active_destinations,
            "unread_messages": unread_messages,
            "yape_share_pct": yape_pct,
            "payment_methods": method_counts,
            "payment_breakdown": payment_breakdown,
            "monthly_revenue": monthly_series,
            "recent_bookings": recent_bookings,
        }

    @staticmethod
    def list_all_bookings() -> list:
        BookingService.sync_automatic_statuses()
        bookings = Booking.query.order_by(Booking.created_at.desc()).all()
        return [b.to_dict(include_pii=True) for b in bookings]

    @staticmethod
    def seed_destinations():
        if Destination.query.count() > 0:
            return
        for item in INITIAL_DESTINATIONS:
            db.session.add(Destination(**item, is_active=True))
        db.session.commit()

    @staticmethod
    def list_destinations(active_only: bool = False) -> list:
        q = Destination.query
        if active_only:
            q = q.filter_by(is_active=True)
        rows = q.order_by(Destination.display_order.asc(), Destination.id.asc()).all()
        return [d.to_dict() for d in rows]

    @staticmethod
    def create_destination(data: dict, actor_user_id: int, actor_email: str) -> dict:
        name = sanitize_text(data.get("name", ""), 150)
        tag = sanitize_text(data.get("tag", "Ica · Perú"), 100)
        description = sanitize_text(data.get("description", ""), 600)
        image_url = (data.get("image_url") or "").strip()[:350]
        filter_key = sanitize_text(data.get("filter_key", "all"), 50).lower()
        if filter_key not in ("all", "huacachina", "paracas", "nasca", "ica", "aventura", "naturaleza", "cultura"):
            filter_key = "all"

        if not name or not description:
            raise ValueError("El nombre y la descripción del destino son obligatorios.")
        if not image_url or not image_url.startswith(("http://", "https://", "frontend/", "images/", "/")):
            image_url = "frontend/images/hero-huacachina.jpg"

        base_slug = _slugify(name)
        slug = base_slug
        counter = 2
        while Destination.query.filter_by(slug=slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1

        max_ord = db.session.query(func.max(Destination.display_order)).scalar() or 0
        dest = Destination(
            slug=slug,
            name=name,
            tag=tag or "Ica · Perú",
            description=description,
            image_url=image_url,
            filter_key=filter_key,
            is_active=bool(data.get("is_active", True)),
            display_order=int(data.get("display_order") or (max_ord + 1)),
        )
        db.session.add(dest)
        db.session.commit()
        log_security_event("ADMIN_DESTINATION_CREATED", user_id=actor_user_id, email=actor_email, details=f"Destino '{dest.name}'")
        return dest.to_dict()

    @staticmethod
    def update_destination(dest_id: int, data: dict, actor_user_id: int, actor_email: str) -> dict:
        dest = Destination.query.filter_by(id=dest_id).first()
        if not dest:
            raise LookupError("Destino no encontrado.")
        if "name" in data and sanitize_text(data["name"], 150):
            dest.name = sanitize_text(data["name"], 150)
        if "tag" in data and sanitize_text(data["tag"], 100):
            dest.tag = sanitize_text(data["tag"], 100)
        if "description" in data and sanitize_text(data["description"], 600):
            dest.description = sanitize_text(data["description"], 600)
        if "image_url" in data and str(data["image_url"]).strip():
            img = str(data["image_url"]).strip()[:350]
            if img.startswith(("http://", "https://", "frontend/", "images/", "/")):
                dest.image_url = img
        if "filter_key" in data:
            fk = sanitize_text(data["filter_key"], 50).lower()
            if fk in ("all", "huacachina", "paracas", "nasca", "ica", "aventura", "naturaleza", "cultura"):
                dest.filter_key = fk
        if "is_active" in data:
            dest.is_active = bool(data["is_active"])
        db.session.commit()
        log_security_event("ADMIN_DESTINATION_UPDATED", user_id=actor_user_id, email=actor_email, details=f"Destino #{dest.id} actualizado")
        return dest.to_dict()

    @staticmethod
    def delete_destination(dest_id: int, actor_user_id: int, actor_email: str) -> dict:
        dest = Destination.query.filter_by(id=dest_id).first()
        if not dest:
            raise LookupError("Destino no encontrado.")
        name = dest.name
        db.session.delete(dest)
        db.session.commit()
        log_security_event("ADMIN_DESTINATION_DELETED", user_id=actor_user_id, email=actor_email, details=f"Destino '{name}' eliminado")
        return {"deleted": True, "id": dest_id, "message": "Destino eliminado correctamente."}

    @staticmethod
    def update_booking_status(reference_code: str, status: str, actor_user_id: int, actor_email: str) -> dict:
        valid = {"pendiente", "confirmada", "completada", "cancelada"}
        st = (status or "").strip().lower()
        if st not in valid:
            raise ValueError("Estado de reserva no válido.")
        booking = Booking.query.filter_by(reference_code=(reference_code or "").strip()).first()
        if not booking:
            raise LookupError("Reserva no encontrada.")
        old_status = booking.status
        booking.status = st
        db.session.commit()
        log_security_event(
            "ADMIN_BOOKING_STATUS_CHANGED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"{booking.reference_code}: {old_status} -> {st}",
        )
        result = booking.to_dict(include_pii=True)
        if st == "cancelada" and old_status != "cancelada":
            emailed, target = BookingService.send_cancellation_confirmation(booking, cancelled_by="admin")
            result["cancellation_emailed"] = emailed
            result["cancellation_email_target"] = target
        return result

    @staticmethod
    def list_all_packages() -> list:
        pkgs = TourPackage.query.order_by(TourPackage.id.asc()).all()
        return [p.to_dict() for p in pkgs]

    @staticmethod
    def create_package(data: dict, actor_user_id: int, actor_email: str) -> dict:
        name = sanitize_text(data.get("name", ""), 180)
        category = sanitize_text(data.get("category", "aventura"), 50).lower()
        duration = sanitize_text(data.get("duration", "Medio Día"), 50)
        description = sanitize_text(data.get("description", ""), 1200)
        image_url = (data.get("image_url") or "").strip()[:300]

        if not name or not description:
            raise ValueError("El nombre y la descripción del paquete son obligatorios.")
        if category not in ("aventura", "naturaleza", "cultura"):
            category = "aventura"

        try:
            price = float(data.get("price", 0))
        except (TypeError, ValueError):
            raise ValueError("Ingresa un precio numérico válido en Soles.")
        if price <= 0:
            raise ValueError("El precio debe ser mayor a 0.")

        try:
            max_capacity = max(1, min(100, int(data.get("max_capacity", 20))))
        except (TypeError, ValueError):
            max_capacity = 20

        if not image_url or not (image_url.startswith("http://") or image_url.startswith("https://") or image_url.startswith("frontend/") or image_url.startswith("images/") or image_url.startswith("/")):
            image_url = "frontend/images/hero-huacachina.jpg"

        raw_highlights = data.get("highlights", [])
        if isinstance(raw_highlights, str):
            hl_list = [sanitize_text(line, 160) for line in raw_highlights.splitlines() if sanitize_text(line, 160)]
        elif isinstance(raw_highlights, list):
            hl_list = [sanitize_text(str(item), 160) for item in raw_highlights if sanitize_text(str(item), 160)]
        else:
            hl_list = []
        if not hl_list:
            hl_list = ["Transporte turístico seguro", "Guía oficial certificado", "Asistencia personalizada"]

        base_slug = _slugify(name)
        slug = base_slug
        counter = 2
        while TourPackage.query.filter_by(slug=slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1

        pkg = TourPackage(
            name=name,
            slug=slug,
            category=category,
            duration=duration or "Medio Día",
            price=round(price, 2),
            description=description,
            image_url=image_url,
            highlights=json.dumps(hl_list, ensure_ascii=False),
            includes=json.dumps(hl_list, ensure_ascii=False),
            itinerary=sanitize_text(data.get("itinerary", ""), 1500),
            max_capacity=max_capacity,
            is_active=bool(data.get("is_active", True)),
        )
        db.session.add(pkg)
        db.session.commit()

        log_security_event(
            "ADMIN_PACKAGE_CREATED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Paquete #{pkg.id} '{pkg.name}' (S/. {pkg.price})",
        )
        return pkg.to_dict()

    @staticmethod
    def update_package(pkg_id: int, data: dict, actor_user_id: int, actor_email: str) -> dict:
        pkg = TourPackage.query.filter_by(id=pkg_id).first()
        if not pkg:
            raise LookupError("Paquete turístico no encontrado.")

        if "name" in data and sanitize_text(data["name"], 180):
            pkg.name = sanitize_text(data["name"], 180)
        if "category" in data:
            cat = sanitize_text(data["category"], 50).lower()
            if cat in ("aventura", "naturaleza", "cultura"):
                pkg.category = cat
        if "duration" in data and sanitize_text(data["duration"], 50):
            pkg.duration = sanitize_text(data["duration"], 50)
        if "price" in data and data["price"] is not None:
            try:
                price = float(data["price"])
            except (TypeError, ValueError):
                raise ValueError("El precio debe ser un número válido.")
            if price <= 0:
                raise ValueError("El precio debe ser mayor a 0.")
            pkg.price = round(price, 2)
        if "description" in data and sanitize_text(data["description"], 1200):
            pkg.description = sanitize_text(data["description"], 1200)
        if "image_url" in data and str(data["image_url"]).strip():
            img = str(data["image_url"]).strip()[:300]
            if img.startswith(("http://", "https://", "frontend/", "images/", "/")):
                pkg.image_url = img
        if "max_capacity" in data and data["max_capacity"] is not None:
            try:
                pkg.max_capacity = max(1, min(100, int(data["max_capacity"])))
            except (TypeError, ValueError):
                pass
        if "highlights" in data:
            raw_hl = data["highlights"]
            if isinstance(raw_hl, str):
                hl_list = [sanitize_text(line, 160) for line in raw_hl.splitlines() if sanitize_text(line, 160)]
            elif isinstance(raw_hl, list):
                hl_list = [sanitize_text(str(item), 160) for item in raw_hl if sanitize_text(str(item), 160)]
            else:
                hl_list = []
            if hl_list:
                pkg.highlights = json.dumps(hl_list, ensure_ascii=False)
        if "is_active" in data:
            pkg.is_active = bool(data["is_active"])

        db.session.commit()
        log_security_event(
            "ADMIN_PACKAGE_UPDATED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Paquete #{pkg.id} actualizado (activo={pkg.is_active}, S/. {pkg.price})",
        )
        return pkg.to_dict()

    @staticmethod
    def delete_package(pkg_id: int, actor_user_id: int, actor_email: str) -> dict:
        pkg = TourPackage.query.filter_by(id=pkg_id).first()
        if not pkg:
            raise LookupError("Paquete turístico no encontrado.")

        linked_bookings = Booking.query.filter_by(package_id=pkg.id).count()
        if linked_bookings > 0:
            pkg.is_active = False
            db.session.commit()
            log_security_event(
                "ADMIN_PACKAGE_ARCHIVED",
                user_id=actor_user_id,
                email=actor_email,
                details=f"Paquete #{pkg.id} ocultado (tiene {linked_bookings} reservas asociadas)",
            )
            return {"deleted": False, "archived": True, "id": pkg.id, "message": "El paquete tenía reservas previas, por lo que fue ocultado del catálogo público."}

        db.session.delete(pkg)
        db.session.commit()
        log_security_event(
            "ADMIN_PACKAGE_DELETED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Paquete #{pkg_id} eliminado",
        )
        return {"deleted": True, "archived": False, "id": pkg_id, "message": "Paquete eliminado correctamente."}

    @staticmethod
    def list_users() -> list:
        users = User.query.order_by(User.created_at.desc()).all()
        return [
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "phone": u.phone or "",
                "role": u.role,
                "is_active": bool(u.is_active),
                "is_verified": bool(u.is_verified),
                "two_factor_enabled": bool(u.two_factor_enabled or u.role in ("admin", "operador")),
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]

    @staticmethod
    def create_admin(data: dict, actor_user_id: int, actor_email: str) -> dict:
        name = sanitize_text(data.get("name", ""), 120)
        email = (data.get("email") or "").strip().lower()
        phone = sanitize_text(data.get("phone", ""), 30)
        password = data.get("password") or ""

        if not name or len(name) < 2:
            raise ValueError("Ingresa el nombre completo del nuevo administrador.")
        if not validate_email(email):
            raise ValueError("El correo electrónico no tiene un formato válido.")
        if User.query.filter_by(email=email).first():
            raise ValueError("Ya existe una cuenta registrada con ese correo electrónico.")

        ok_pwd, pwd_msg = validate_password_strength(password)
        if not ok_pwd:
            raise ValueError(pwd_msg)

        new_admin = User(
            name=name,
            email=email,
            phone=phone or None,
            role="admin",
            is_active=True,
            is_verified=True,
            two_factor_enabled=True,
            created_at=now_lima(),
        )
        new_admin.set_password(password)
        db.session.add(new_admin)
        db.session.commit()

        log_security_event(
            "ADMIN_ACCOUNT_CREATED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Nuevo administrador creado: {email}",
        )
        return new_admin.to_dict()

    @staticmethod
    def update_user(target_user_id: int, data: dict, actor_user_id: int, actor_email: str) -> dict:
        user = User.query.filter_by(id=target_user_id).first()
        if not user:
            raise LookupError("Usuario no encontrado.")

        if target_user_id == actor_user_id:
            if "role" in data and str(data["role"]).lower() != "admin":
                raise ValueError("No puedes quitarte el rol de administrador a ti mismo.")
            if "is_active" in data and not bool(data["is_active"]):
                raise ValueError("No puedes desactivar tu propia cuenta de administrador.")

        if "role" in data:
            new_role = str(data["role"]).strip().lower()
            if new_role not in ("cliente", "operador", "admin"):
                raise ValueError("Rol inválido.")
            user.role = new_role
            if new_role in ("admin", "operador"):
                user.two_factor_enabled = True

        if "is_active" in data:
            user.is_active = bool(data["is_active"])

        db.session.commit()
        log_security_event(
            "ADMIN_USER_UPDATED",
            user_id=actor_user_id,
            email=actor_email,
            details=f"Usuario #{user.id} ({user.email}) -> rol={user.role}, activo={user.is_active}",
        )
        return user.to_dict()

    @staticmethod
    def list_messages() -> list:
        msgs = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(50).all()
        return [m.to_dict() for m in msgs]

    @staticmethod
    def update_message_status(msg_id: int, status: str) -> dict:
        msg = ContactMessage.query.filter_by(id=msg_id).first()
        if not msg:
            raise LookupError("Mensaje no encontrado.")
        msg.status = sanitize_text(status or "atendido", 30) or "atendido"
        db.session.commit()
        return msg.to_dict()
