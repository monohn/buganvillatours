import os
import tempfile
import unittest
import uuid
from datetime import date, datetime, timedelta

# Isolate unit tests from the real local buganvilla.db so test users never pollute production/dev data
_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(prefix="buganvilla_test_", suffix=".db")
os.close(_TEST_DB_FD)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"

from backend.app import create_app
from backend.models import db, User, UserSession, Booking
from backend.services.email_service import EmailService
from backend.time_utils import now_lima, today_lima


def tearDownModule():
    if os.path.exists(_TEST_DB_PATH):
        try:
            os.remove(_TEST_DB_PATH)
        except OSError:
            pass


class BuganvillaBackendTestCase(unittest.TestCase):
    def setUp(self):
        EmailService.clear_outbox()
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_01_health_check_and_security_headers(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "online")
        self.assertEqual(data["currency"], "PEN (S/.)")
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")
        self.assertIn("Content-Security-Policy", res.headers)

    def test_02_get_tours_and_currencies(self):
        res = self.client.get("/api/tours")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertGreaterEqual(data["count"], 8)
        self.assertEqual(data["currency"], "PEN")

        # USD (must round UP to next whole integer, e.g. 85 * 0.2667 = 22.67 -> 23.00)
        res_usd = self.client.get("/api/tours?currency=USD")
        self.assertEqual(res_usd.status_code, 200)
        data_usd = res_usd.get_json()
        self.assertEqual(data_usd["currency"], "USD")
        self.assertIn("$", data_usd["data"][0]["price_formatted"])
        self.assertEqual(data_usd["data"][0]["price"], 23.0)
        from backend.services.currency_service import CurrencyService
        self.assertEqual(CurrencyService.ceil_amount(32.23), 33.0)

        res_rates = self.client.get("/api/info/currency/rates")
        self.assertEqual(res_rates.status_code, 200)
        data_rates = res_rates.get_json()
        self.assertIn("USD", data_rates["rates"])
        self.assertIn("EUR", data_rates["rates"])

    def test_03_auth_register_blocks_first_login_until_otp_verified(self):
        email = f"test_{uuid.uuid4().hex[:8]}@viajero.pe"
        reg_res = self.client.post("/api/auth/register", json={
            "name": "Viajero Ica Test",
            "email": email,
            "password": "password123",
            "phone": "+51 956 111 222",
            "document_number": "48592019"
        })
        self.assertEqual(reg_res.status_code, 201)
        reg_data = reg_res.get_json()
        self.assertTrue(reg_data["success"])
        # Security: OTP and JWT must NEVER be leaked in registration response
        self.assertNotIn("verification_code", reg_data["data"])
        self.assertNotIn("token", reg_data["data"])

        # Attempting 1st login before verification must be blocked with 403 + requires_verification
        login_unverified = self.client.post("/api/auth/login", json={
            "email": email,
            "password": "password123"
        })
        self.assertEqual(login_unverified.status_code, 403)
        self.assertTrue(login_unverified.get_json()["requires_verification"])

        # Retrieve latest OTP sent via EmailService outbox
        v_code = EmailService.get_last_code(email)
        self.assertEqual(len(v_code), 6)

        ver_res = self.client.post("/api/auth/verify-code", json={
            "email": email,
            "code": v_code
        })
        self.assertEqual(ver_res.status_code, 200)
        ver_data = ver_res.get_json()
        self.assertTrue(ver_data["data"]["user"]["is_verified"])
        token = ver_data["data"]["token"]
        self.assertIn("idle_timeout_minutes", ver_data["data"])

        prof_res = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(prof_res.status_code, 200)
        self.assertEqual(prof_res.get_json()["data"]["name"], "Viajero Ica Test")

        # Update profile appearance (dark theme, avatar photo, phone)
        upd_res = self.client.put("/api/auth/profile", headers={"Authorization": f"Bearer {token}"}, json={
            "name": "Viajero Actualizado",
            "phone": "+51 999 888 777",
            "theme_preference": "dark",
            "avatar_url": "data:image/jpeg;base64,/9j/4AAQSkZJRg=="
        })
        self.assertEqual(upd_res.status_code, 200)
        upd_user = upd_res.get_json()["data"]
        self.assertEqual(upd_user["theme_preference"], "dark")
        self.assertTrue(upd_user["avatar_url"].startswith("data:image/jpeg;base64,"))

        # Update email & password now requires 6-digit OTP verification (same security as 1st login)
        new_email = f"updated_{uuid.uuid4().hex[:8]}@viajero.pe"
        cred_res = self.client.put("/api/auth/security-settings", headers={"Authorization": f"Bearer {token}"}, json={
            "current_password": "password123",
            "new_email": new_email,
            "new_password": "NewPassword99",
            "two_factor_enabled": False
        })
        self.assertEqual(cred_res.status_code, 200)
        cred_data = cred_res.get_json()
        self.assertTrue(cred_data["requires_otp"])
        challenge_token = cred_data["data"]["challenge_token"]

        cred_otp = EmailService.get_last_code(email)
        self.assertEqual(len(cred_otp), 6)

        confirm_res = self.client.post("/api/auth/confirm-credential-change", headers={"Authorization": f"Bearer {token}"}, json={
            "challenge_token": challenge_token,
            "code": cred_otp
        })
        self.assertEqual(confirm_res.status_code, 200)
        confirm_data = confirm_res.get_json()
        self.assertEqual(confirm_data["data"]["email"], new_email)
        new_token = confirm_data["token"]

        prof2 = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {new_token}"})
        self.assertEqual(prof2.status_code, 200)
        self.assertEqual(prof2.get_json()["data"]["email"], new_email)

        # Previous session token must be revoked after credential change
        old_prof = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(old_prof.status_code, 401)

    def test_04_create_booking_multi_currency_and_pay_paypal(self):
        future_date = (date.today() + timedelta(days=5)).strftime("%Y-%m-%d")
        b_res = self.client.post("/api/bookings", json={
            "package_id": 1,
            "booking_date": future_date,
            "travelers": 2,
            "currency": "USD",
            "titular_name": "John Smith",
            "titular_doc": "USA-998811",
            "titular_phone": "+1 415 555 2671",
            "titular_email": "johnsmith@gmail.com",
            "hotel_pickup": "Hotel Las Dunas, Ica",
            "notes": "Arriving from Lima by luxury bus"
        })
        self.assertEqual(b_res.status_code, 201)
        b_data = b_res.get_json()["data"]
        ref_code = b_data["reference_code"]
        access_token = b_data["access_token"]
        self.assertEqual(b_data["currency"], "USD")
        self.assertIn("$", b_data["total_formatted"])

        # Unauthorized lookup without token/access_token must fail (anti-IDOR)
        unauth_get = self.client.get(f"/api/bookings/{ref_code}")
        self.assertEqual(unauth_get.status_code, 403)

        # Pay with PayPal using signed booking access_token
        pay_res = self.client.post("/api/payments/process", json={
            "reference_code": ref_code,
            "access_token": access_token,
            "method": "paypal",
            "order_id": "PAYPAL-ORD-TEST-99"
        })
        self.assertEqual(pay_res.status_code, 200)
        pay_json = pay_res.get_json()
        self.assertTrue(pay_json["receipt_emailed"])
        self.assertEqual(pay_json["receipt_email_target"], "johnsmith@gmail.com")
        sent_mail = EmailService.get_last_voucher_email("johnsmith@gmail.com")
        self.assertEqual(sent_mail.get("voucher_code"), ref_code)
        voucher = pay_json["voucher"]
        self.assertEqual(voucher["status"], "confirmada")
        self.assertEqual(voucher["payment_details"]["method"], "PAYPAL")
        self.assertEqual(voucher["booking_details"]["currency"], "USD")

    def test_05_create_booking_and_pay_yape(self):
        future_date = (date.today() + timedelta(days=3)).strftime("%Y-%m-%d")
        b_res = self.client.post("/api/bookings", json={
            "package_id": 2,
            "booking_date": future_date,
            "travelers": 1,
            "currency": "PEN",
            "titular_name": "Carla Quispe",
            "titular_doc": "71829103",
            "titular_phone": "+51 956 789 012",
            "titular_email": "carla@gmail.com"
        })
        self.assertEqual(b_res.status_code, 201)
        b_data = b_res.get_json()["data"]
        ref_code = b_data["reference_code"]
        access_token = b_data["access_token"]

        bad_yape = self.client.post("/api/payments/process", json={
            "reference_code": ref_code,
            "access_token": access_token,
            "method": "yape",
            "approval_code": "12"
        })
        self.assertEqual(bad_yape.status_code, 400)

        pay_res = self.client.post("/api/payments/process", json={
            "reference_code": ref_code,
            "access_token": access_token,
            "method": "yape",
            "approval_code": "918"
        })
        self.assertEqual(pay_res.status_code, 200)
        pay_json = pay_res.get_json()
        self.assertTrue(pay_json["receipt_emailed"])
        sent_mail = EmailService.get_last_voucher_email("carla@gmail.com")
        self.assertEqual(sent_mail.get("voucher_code"), ref_code)
        voucher = pay_json["voucher"]
        self.assertEqual(voucher["payment_details"]["approval_code"], "918")
        self.assertEqual(voucher["status"], "confirmada")

    def test_06_contact_submission_and_honeypot_antispam(self):
        # Valid human submission (XSS script tags stripped)
        res = self.client.post("/api/contact", json={
            "name": "Maria Elena",
            "email": "maria@gmail.com",
            "phone": "+51 988 777 666",
            "tour_interest": "Sobrevuelo Líneas de Nasca",
            "message": "Hola <script>alert(1)</script> disponibilidad para 2 personas?"
        })
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertNotIn("<script>", data["whatsapp_direct_url"])

        # Bot filling honeypot trap field must be blocked
        bot_res = self.client.post("/api/contact", json={
            "name": "Spam Bot",
            "email": "bot@spam.com",
            "message": "Buy links now",
            "website_url": "http://spam.example.com"
        })
        self.assertEqual(bot_res.status_code, 400)

    def test_07_role_based_idle_timeout_logout_and_lockout(self):
        email = f"admin_{uuid.uuid4().hex[:8]}@buganvillatours.com.pe"
        with self.app.app_context():
            u = User(
                name="Admin Seguridad",
                email=email,
                role="admin",
                is_active=True,
                is_verified=True,
                two_factor_enabled=True
            )
            u.set_password("AdminPass123")
            db.session.add(u)
            db.session.commit()

        # Test account lockout after 5 wrong password attempts
        for _ in range(5):
            bad_res = self.client.post("/api/auth/login", json={"email": email, "password": "wrongpassword"})
            self.assertEqual(bad_res.status_code, 401)
        locked_res = self.client.post("/api/auth/login", json={"email": email, "password": "AdminPass123"})
        self.assertEqual(locked_res.status_code, 423)

        # Unlock for 2FA & idle timeout test
        with self.app.app_context():
            u = User.query.filter_by(email=email).first()
            u.failed_login_attempts = 0
            u.locked_until = None
            db.session.commit()

        # Login triggers 2FA challenge for admin
        l_res = self.client.post("/api/auth/login", json={"email": email, "password": "AdminPass123"})
        self.assertEqual(l_res.status_code, 200)
        l_data = l_res.get_json()
        self.assertTrue(l_data["requires_2fa"])
        challenge_token = l_data["data"]["challenge_token"]

        otp = EmailService.get_last_code(email)
        self.assertEqual(len(otp), 6)

        v2fa = self.client.post("/api/auth/verify-2fa", json={
            "challenge_token": challenge_token,
            "code": otp
        })
        self.assertEqual(v2fa.status_code, 200)
        token = v2fa.get_json()["data"]["token"]
        self.assertEqual(v2fa.get_json()["data"]["idle_timeout_minutes"], 15)

        # Active session works
        s_res = self.client.get("/api/auth/session-status", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(s_res.status_code, 200)
        self.assertEqual(s_res.get_json()["data"]["idle_timeout_minutes"], 15)

        # Simulate 16 minutes of inactivity (Lima time) -> must automatically expire with 401
        with self.app.app_context():
            sess = UserSession.query.filter_by(user_id=User.query.filter_by(email=email).first().id, is_revoked=False).first()
            sess.last_activity_at = now_lima() - timedelta(minutes=16)
            db.session.commit()

        expired_res = self.client.get("/api/auth/session-status", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(expired_res.status_code, 401)
        self.assertEqual(expired_res.get_json().get("code"), "SESSION_IDLE_TIMEOUT")

    def test_08_my_bookings_requires_authentication(self):
        res = self.client.get("/api/bookings/my-bookings?email=diego@ejemplo.com")
        self.assertEqual(res.status_code, 401)

    def test_09_forgot_and_reset_password_flow(self):
        email = f"reset_{uuid.uuid4().hex[:8]}@viajero.pe"
        reg_res = self.client.post("/api/auth/register", json={
            "name": "Usuario Reset",
            "email": email,
            "password": "OldPassword123",
            "phone": "+51 955 111 000"
        })
        self.assertEqual(reg_res.status_code, 201)
        code = EmailService.get_last_code(email)
        ver_res = self.client.post("/api/auth/verify-code", json={"email": email, "code": code})
        self.assertEqual(ver_res.status_code, 200)
        old_token = ver_res.get_json()["data"]["token"]

        # Anti-enumeration: unknown email must also return 200 generic success
        unknown_res = self.client.post("/api/auth/forgot-password", json={
            "email": f"nobody_{uuid.uuid4().hex[:8]}@viajero.pe"
        })
        self.assertEqual(unknown_res.status_code, 200)

        # Request reset link for registered email
        forgot_res = self.client.post("/api/auth/forgot-password", json={"email": email})
        self.assertEqual(forgot_res.status_code, 200)
        reset_token = EmailService.get_last_reset_token(email)
        self.assertTrue(reset_token and len(reset_token) >= 20)

        # Reset password with single-use token
        reset_res = self.client.post("/api/auth/reset-password", json={
            "token": reset_token,
            "new_password": "NewStrongPass99"
        })
        self.assertEqual(reset_res.status_code, 200)

        # Active sessions created before reset must be invalidated
        old_prof = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {old_token}"})
        self.assertEqual(old_prof.status_code, 401)

        # Token must be single-use
        reuse_res = self.client.post("/api/auth/reset-password", json={
            "token": reset_token,
            "new_password": "AnotherPass99"
        })
        self.assertGreaterEqual(reuse_res.status_code, 400)

        # Old password fails, new password succeeds
        bad_login = self.client.post("/api/auth/login", json={"email": email, "password": "OldPassword123"})
        self.assertEqual(bad_login.status_code, 401)
        good_login = self.client.post("/api/auth/login", json={"email": email, "password": "NewStrongPass99"})
        self.assertEqual(good_login.status_code, 200)

    def test_10_edit_and_delete_booking_persistence(self):
        # Register & verify owner (user A) and stranger (user B)
        email_a = f"owner_{uuid.uuid4().hex[:8]}@viajero.pe"
        email_b = f"other_{uuid.uuid4().hex[:8]}@viajero.pe"
        for em in (email_a, email_b):
            r = self.client.post("/api/auth/register", json={
                "name": "Viajero Test",
                "email": em,
                "password": "Password123",
                "phone": "+51 955 222 333"
            })
            self.assertEqual(r.status_code, 201)

        token_a = self.client.post("/api/auth/verify-code", json={
            "email": email_a,
            "code": EmailService.get_last_code(email_a)
        }).get_json()["data"]["token"]
        token_b = self.client.post("/api/auth/verify-code", json={
            "email": email_b,
            "code": EmailService.get_last_code(email_b)
        }).get_json()["data"]["token"]

        date_1 = (date.today() + timedelta(days=6)).strftime("%Y-%m-%d")
        date_2 = (date.today() + timedelta(days=9)).strftime("%Y-%m-%d")

        create_res = self.client.post("/api/bookings", headers={"Authorization": f"Bearer {token_a}"}, json={
            "package_id": 1,
            "booking_date": date_1,
            "travelers": 2,
            "currency": "PEN",
            "titular_name": "Ana Rojas",
            "titular_doc": "44556677",
            "titular_phone": "+51 955 444 333",
            "titular_email": email_a,
            "hotel_pickup": "Hotel Mossone",
            "notes": "Turno manana"
        })
        self.assertEqual(create_res.status_code, 201)
        ref_code = create_res.get_json()["data"]["reference_code"]

        # Anti-IDOR: user B cannot edit or delete user A's booking
        forbid_put = self.client.put(f"/api/bookings/{ref_code}", headers={"Authorization": f"Bearer {token_b}"}, json={
            "travelers": 5
        })
        self.assertEqual(forbid_put.status_code, 403)
        forbid_del = self.client.delete(f"/api/bookings/{ref_code}", headers={"Authorization": f"Bearer {token_b}"})
        self.assertEqual(forbid_del.status_code, 403)

        # User A edits all booking options and suboptions
        upd_res = self.client.put(f"/api/bookings/{ref_code}", headers={"Authorization": f"Bearer {token_a}"}, json={
            "package_id": 2,
            "booking_date": date_2,
            "travelers": 4,
            "currency": "USD",
            "titular_name": "Ana Maria Rojas",
            "titular_doc": "99887766",
            "titular_phone": "+51 911 222 333",
            "titular_email": email_a,
            "hotel_pickup": "Plaza de Armas Ica",
            "notes": "Salida privada temprano"
        })
        self.assertEqual(upd_res.status_code, 200)
        upd_data = upd_res.get_json()["data"]
        self.assertEqual(upd_data["package_id"], 2)
        self.assertEqual(upd_data["travelers"], 4)
        self.assertEqual(upd_data["currency"], "USD")
        self.assertEqual(upd_data["titular_name"], "Ana Maria Rojas")
        self.assertEqual(upd_data["hotel_pickup"], "Plaza de Armas Ica")
        self.assertEqual(upd_data["notes"], "Salida privada temprano")
        self.assertGreater(upd_data["total_amount"], 0)

        # Verify DB persistence via my-bookings
        list_res = self.client.get("/api/bookings/my-bookings", headers={"Authorization": f"Bearer {token_a}"})
        self.assertEqual(list_res.status_code, 200)
        matched = [b for b in list_res.get_json()["data"] if b["reference_code"] == ref_code]
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["package_id"], 2)
        self.assertEqual(matched[0]["hotel_pickup"], "Plaza de Armas Ica")

        # User A cancels booking -> automatically sets status to 'cancelada' and sends cancellation email
        cancel_res = self.client.post(f"/api/bookings/{ref_code}/cancel", headers={"Authorization": f"Bearer {token_a}"})
        self.assertEqual(cancel_res.status_code, 200)
        cancel_data = cancel_res.get_json()["data"]
        self.assertEqual(cancel_data["status"], "cancelada")
        self.assertTrue(cancel_data.get("cancellation_emailed"))
        cancel_mail = EmailService.get_last_cancellation_email(email_a)
        self.assertEqual(cancel_mail.get("voucher_code"), ref_code)

        # User A deletes cancelled booking cleanly
        del_res = self.client.delete(f"/api/bookings/{ref_code}", headers={"Authorization": f"Bearer {token_a}"})
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.get_json()["success"])

        # Verify booking no longer exists
        after_get = self.client.get(f"/api/bookings/{ref_code}", headers={"Authorization": f"Bearer {token_a}"})
        self.assertEqual(after_get.status_code, 404)

    def test_11_admin_rbac_packages_and_site_cms_control(self):
        # 1. Regular client must be blocked (403) from all /api/admin/* endpoints
        client_email = f"cli_{uuid.uuid4().hex[:8]}@viajero.pe"
        self.client.post("/api/auth/register", json={
            "name": "Cliente Comun",
            "email": client_email,
            "password": "Password123",
            "phone": "+51 955 000 111"
        })
        cli_token = self.client.post("/api/auth/verify-code", json={
            "email": client_email,
            "code": EmailService.get_last_code(client_email)
        }).get_json()["data"]["token"]

        for path in ("/api/admin/overview", "/api/admin/bookings", "/api/admin/packages", "/api/admin/users", "/api/admin/site-content"):
            forbid = self.client.get(path, headers={"Authorization": f"Bearer {cli_token}"})
            self.assertEqual(forbid.status_code, 403)

        # 2. Admin login enforces 2FA and returns 15-min idle timeout
        admin_email = f"adm_{uuid.uuid4().hex[:8]}@buganvillatours.com.pe"
        with self.app.app_context():
            adm = User(
                name="Admin Control",
                email=admin_email,
                role="admin",
                is_active=True,
                is_verified=True,
                two_factor_enabled=True
            )
            adm.set_password("AdminStrong2026")
            db.session.add(adm)
            db.session.commit()

        l_res = self.client.post("/api/auth/login", json={"email": admin_email, "password": "AdminStrong2026"})
        self.assertEqual(l_res.status_code, 200)
        self.assertTrue(l_res.get_json()["requires_2fa"])
        ch_tok = l_res.get_json()["data"]["challenge_token"]
        v_res = self.client.post("/api/auth/verify-2fa", json={
            "challenge_token": ch_tok,
            "code": EmailService.get_last_code(admin_email)
        })
        self.assertEqual(v_res.status_code, 200)
        adm_token = v_res.get_json()["data"]["token"]
        self.assertEqual(v_res.get_json()["data"]["idle_timeout_minutes"], 15)
        adm_headers = {"Authorization": f"Bearer {adm_token}"}

        # 3. Admin overview & package CRUD
        ov_res = self.client.get("/api/admin/overview", headers=adm_headers)
        self.assertEqual(ov_res.status_code, 200)
        self.assertIn("confirmed_revenue_pen", ov_res.get_json()["data"])

        new_pkg = self.client.post("/api/admin/packages", headers=adm_headers, json={
            "name": "Tour Test VIP Dunas",
            "category": "aventura",
            "duration": "Medio Dia",
            "price": 150,
            "max_capacity": 12,
            "description": "Experiencia privada de prueba en las dunas.",
            "is_active": True
        })
        self.assertEqual(new_pkg.status_code, 201)
        pkg_id = new_pkg.get_json()["data"]["id"]

        upd_pkg = self.client.put(f"/api/admin/packages/{pkg_id}", headers=adm_headers, json={"price": 175, "is_active": False})
        self.assertEqual(upd_pkg.status_code, 200)
        self.assertEqual(upd_pkg.get_json()["data"]["price_pen"], 175.0)
        self.assertFalse(upd_pkg.get_json()["data"]["is_active"])

        del_pkg = self.client.delete(f"/api/admin/packages/{pkg_id}", headers=adm_headers)
        self.assertEqual(del_pkg.status_code, 200)

        # 4. Admin Destinations CRUD reflected in public /api/tours/destinations
        new_dest = self.client.post("/api/admin/destinations", headers=adm_headers, json={
            "name": "Reserva San Fernando",
            "tag": "Marcona · Costa",
            "description": "Bahía virgen con cóndores andinos y lobos marinos.",
            "image_url": "frontend/images/paracas-playa-roja.jpg",
            "filter_key": "naturaleza",
            "is_active": True
        })
        self.assertEqual(new_dest.status_code, 201)
        dest_id = new_dest.get_json()["data"]["id"]

        pub_dests = self.client.get("/api/tours/destinations").get_json()["data"]
        self.assertTrue(any(d["id"] == dest_id for d in pub_dests))

        del_dest = self.client.delete(f"/api/admin/destinations/{dest_id}", headers=adm_headers)
        self.assertEqual(del_dest.status_code, 200)

        # 5. Admin creates a new administrator profile cleanly (and client is forbidden)
        new_adm_email = f"nuevo_adm_{uuid.uuid4().hex[:6]}@buganvillatours.com.pe"
        forbid_adm = self.client.post("/api/admin/admins", headers={"Authorization": f"Bearer {cli_token}"}, json={
            "name": "No Permitido",
            "email": new_adm_email,
            "password": "Password123"
        })
        self.assertEqual(forbid_adm.status_code, 403)

        created_adm = self.client.post("/api/admin/admins", headers=adm_headers, json={
            "name": "Andrea Salazar",
            "email": new_adm_email,
            "phone": "+51 955 888 999",
            "password": "AdminNuevo2026"
        })
        self.assertEqual(created_adm.status_code, 201)
        self.assertEqual(created_adm.get_json()["data"]["role"], "admin")

    def test_12_multiple_sequential_purchases_and_paid_cancellation_emails(self):
        client_email = f"multi_{uuid.uuid4().hex[:8]}@viajero.pe"
        self.client.post("/api/auth/register", json={
            "name": "Viajero Frecuente",
            "email": client_email,
            "password": "Password123",
            "phone": "+51 955 333 444"
        })
        cli_token = self.client.post("/api/auth/verify-code", json={
            "email": client_email,
            "code": EmailService.get_last_code(client_email)
        }).get_json()["data"]["token"]
        cli_headers = {"Authorization": f"Bearer {cli_token}"}

        purchases = [
            {"package_id": 1, "currency": "PEN", "method": "yape", "approval_code": "112"},
            {"package_id": 2, "currency": "PEN", "method": "tarjeta", "card_number": "4557880011229812"},
            {"package_id": 3, "currency": "USD", "method": "paypal", "order_id": "ORD-MULTI-03"},
        ]

        ref_codes = []
        for idx, item in enumerate(purchases, start=1):
            b_res = self.client.post("/api/bookings", headers=cli_headers, json={
                "package_id": item["package_id"],
                "booking_date": (date.today() + timedelta(days=4 + idx)).strftime("%Y-%m-%d"),
                "travelers": 2,
                "currency": item["currency"],
                "titular_name": "Viajero Frecuente",
                "titular_doc": "70123456",
                "titular_phone": "+51 955 333 444",
                "titular_email": client_email,
            })
            self.assertEqual(b_res.status_code, 201)
            b_data = b_res.get_json()["data"]
            ref_code = b_data["reference_code"]
            ref_codes.append(ref_code)

            pay_payload = {
                "reference_code": ref_code,
                "access_token": b_data["access_token"],
                "method": item["method"],
            }
            for k in ("approval_code", "card_number", "order_id"):
                if k in item:
                    pay_payload[k] = item[k]

            p_res = self.client.post("/api/payments/process", headers=cli_headers, json=pay_payload)
            self.assertEqual(p_res.status_code, 200)
            p_json = p_res.get_json()
            self.assertTrue(p_json["receipt_emailed"])
            self.assertEqual(p_json["receipt_email_target"], client_email)

        vouchers = EmailService.get_voucher_emails(client_email)
        self.assertEqual(len(vouchers), 3)
        self.assertEqual([v["voucher_code"] for v in vouchers], ref_codes)
        self.assertEqual(len({v["subject"] for v in vouchers}), 3)

        # Client cancels a paid booking (#2) -> must receive cancellation confirmation email
        c_res = self.client.post(f"/api/bookings/{ref_codes[1]}/cancel", headers=cli_headers)
        self.assertEqual(c_res.status_code, 200)
        c_data = c_res.get_json()["data"]
        self.assertEqual(c_data["status"], "cancelada")
        self.assertTrue(c_data["cancellation_emailed"])
        self.assertEqual(c_data["cancellation_email_target"], client_email)
        c_mail = EmailService.get_last_cancellation_email(client_email)
        self.assertEqual(c_mail.get("voucher_code"), ref_codes[1])

        # Attempting to pay a cancelled booking must fail cleanly
        pay_cancelled = self.client.post("/api/payments/process", headers=cli_headers, json={
            "reference_code": ref_codes[1],
            "method": "yape",
            "approval_code": "445"
        })
        self.assertEqual(pay_cancelled.status_code, 400)

        # Admin cancels booking (#3) -> must also trigger cancellation email
        admin_email = f"adm_cancel_{uuid.uuid4().hex[:6]}@buganvillatours.com.pe"
        with self.app.app_context():
            adm = User(
                name="Admin Cancel",
                email=admin_email,
                role="admin",
                is_active=True,
                is_verified=True,
                two_factor_enabled=True
            )
            adm.set_password("AdminCancel2026")
            db.session.add(adm)
            db.session.commit()

        l_res = self.client.post("/api/auth/login", json={"email": admin_email, "password": "AdminCancel2026"})
        ch_tok = l_res.get_json()["data"]["challenge_token"]
        adm_token = self.client.post("/api/auth/verify-2fa", json={
            "challenge_token": ch_tok,
            "code": EmailService.get_last_code(admin_email)
        }).get_json()["data"]["token"]

        adm_cancel = self.client.patch(
            f"/api/admin/bookings/{ref_codes[2]}/status",
            headers={"Authorization": f"Bearer {adm_token}"},
            json={"status": "cancelada"}
        )
        self.assertEqual(adm_cancel.status_code, 200)
        self.assertTrue(adm_cancel.get_json()["data"].get("cancellation_emailed"))
        self.assertEqual(EmailService.get_last_cancellation_email(client_email).get("voucher_code"), ref_codes[2])


if __name__ == "__main__":
    unittest.main()
