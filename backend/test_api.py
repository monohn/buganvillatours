import unittest
import uuid
from datetime import date, datetime, timedelta
from backend.app import create_app
from backend.models import db, User, UserSession, Booking
from backend.services.email_service import EmailService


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

        # Update email & password cleanly
        new_email = f"updated_{uuid.uuid4().hex[:8]}@viajero.pe"
        cred_res = self.client.put("/api/auth/security-settings", headers={"Authorization": f"Bearer {token}"}, json={
            "current_password": "password123",
            "new_email": new_email,
            "new_password": "NewPassword99",
            "two_factor_enabled": False
        })
        self.assertEqual(cred_res.status_code, 200)
        cred_data = cred_res.get_json()
        self.assertEqual(cred_data["data"]["email"], new_email)
        new_token = cred_data["token"]
        prof2 = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {new_token}"})
        self.assertEqual(prof2.status_code, 200)
        self.assertEqual(prof2.get_json()["data"]["email"], new_email)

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
        voucher = pay_res.get_json()["voucher"]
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

        pay_res = self.client.post("/api/payments/process", json={
            "reference_code": ref_code,
            "access_token": access_token,
            "method": "yape",
            "approval_code": "918273"
        })
        self.assertEqual(pay_res.status_code, 200)
        voucher = pay_res.get_json()["voucher"]
        self.assertEqual(voucher["payment_details"]["approval_code"], "918273")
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
        self.assertEqual(v2fa.get_json()["data"]["idle_timeout_minutes"], 10)

        # Active session works
        s_res = self.client.get("/api/auth/session-status", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(s_res.status_code, 200)
        self.assertEqual(s_res.get_json()["data"]["idle_timeout_minutes"], 10)

        # Simulate 11 minutes of inactivity -> admin role limit (10 min) must auto-revoke
        with self.app.app_context():
            sess = UserSession.query.filter_by(role="admin", is_revoked=False).order_by(UserSession.id.desc()).first()
            sess.last_activity_at = datetime.utcnow() - timedelta(minutes=11)
            db.session.commit()

        expired_res = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(expired_res.status_code, 401)
        self.assertEqual(expired_res.get_json()["code"], "SESSION_IDLE_TIMEOUT")

    def test_08_my_bookings_requires_authentication(self):
        res = self.client.get("/api/bookings/my-bookings?email=diego@ejemplo.com")
        self.assertEqual(res.status_code, 401)


if __name__ == "__main__":
    unittest.main()
