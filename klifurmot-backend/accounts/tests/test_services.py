from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from accounts import services
from accounts.models import Country, UserAccount
from core.email import EmailSendError

PASSWORD = "secretpassword123"
GOOGLE_DATA = {
    "email": "TEST@GMAIL.COM",
    "name": "Google Name",
    "sub": "google_123",
}


def create_user(email="mundi@gmail.com", username="mundi", **account_fields):
    user = User.objects.create_user(username=username, email=email, password=PASSWORD)
    account = UserAccount.objects.create(
        user=user,
        full_name=account_fields.pop("full_name", "Test User"),
        **account_fields,
    )
    return user, account


class LoginServiceTest(TestCase):
    def setUp(self):
        # login() sleeps to a minimum of 0.5s against timing attacks; skip that here.
        patcher = patch("accounts.services.time.sleep")
        patcher.start()
        self.addCleanup(patcher.stop)

        self.user, self.account = create_user()

    def test_login_success_with_case_insensitive_email(self):
        result = services.login(email="MUNDI@GMAIL.COM", password=PASSWORD)

        self.assertEqual(result["user"].pk, self.user.pk)
        self.assertEqual(result["user_account"].pk, self.account.pk)
        self.assertIsInstance(result["access"], str)
        self.assertIsInstance(result["refresh"], str)

    def test_login_rejects_bad_credentials(self):
        cases = [
            ("mundi@gmail.com", "wrongpassword"),
            ("mundi@gmail.com", PASSWORD.upper()),
            ("nobody@gmail.com", PASSWORD),
        ]
        for email, password in cases:
            with (
                self.subTest(email=email, password=password),
                self.assertRaises(ValueError),
            ):
                services.login(email=email, password=password)

    def test_login_rejects_inactive_user(self):
        self.user.is_active = False
        self.user.save()

        with self.assertRaises(ValueError):
            services.login(email="mundi@gmail.com", password=PASSWORD)

    def test_login_rejects_deleted_account(self):
        self.account.deleted = True
        self.account.save()

        with self.assertRaises(ValueError):
            services.login(email="mundi@gmail.com", password=PASSWORD)


class RegisterServiceTest(TestCase):
    def setUp(self):
        self.country = Country.objects.create(
            country_code="IS", name_en="Iceland", name_local="Ísland"
        )
        self.data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "ComplexPass123!",
            "full_name": "Test User",
            "gender": "KK",
            "date_of_birth": "1990-01-01",
            "nationality": "IS",
            "height_cm": 180,
            "wingspan_cm": 185,
        }

    def test_register_success(self):
        result = services.register(**self.data)

        account = result["user_account"]
        self.assertEqual(result["user"].email, "test@example.com")
        self.assertEqual(account.nationality, self.country)
        self.assertEqual(account.height_cm, 180)
        self.assertEqual(account.wingspan_cm, 185)
        self.assertIn("access", result)
        self.assertIn("refresh", result)

    def test_register_duplicate_email(self):
        services.register(**self.data)

        with self.assertRaises(IntegrityError):
            services.register(**{**self.data, "username": "other"})

    def test_register_duplicate_username(self):
        services.register(**self.data)

        with self.assertRaises(IntegrityError):
            services.register(**{**self.data, "email": "other@example.com"})


@patch("accounts.services.id_token.verify_oauth2_token")
class GoogleLoginServiceTest(TestCase):
    def test_existing_user_logs_in_and_gets_google_id(self, mock_verify):
        user, account = create_user(email="test@gmail.com", full_name="My Name")
        mock_verify.return_value = GOOGLE_DATA

        result = services.google_login(google_token="token")

        account.refresh_from_db()
        self.assertEqual(result["user"].pk, user.pk)
        self.assertIn("access", result)
        self.assertEqual(account.google_id, "google_123")
        self.assertEqual(account.full_name, "My Name")

    def test_existing_google_id_is_not_overwritten(self, mock_verify):
        _, account = create_user(email="test@gmail.com", google_id="old_id")
        mock_verify.return_value = GOOGLE_DATA

        services.google_login(google_token="token")

        account.refresh_from_db()
        self.assertEqual(account.google_id, "old_id")

    def test_unknown_email_must_register_first(self, mock_verify):
        mock_verify.return_value = GOOGLE_DATA

        with self.assertRaisesMessage(ValueError, "register first"):
            services.google_login(google_token="token")

        self.assertFalse(User.objects.exists())

    def test_deleted_account_is_rejected(self, mock_verify):
        create_user(email="test@gmail.com", deleted=True)
        mock_verify.return_value = GOOGLE_DATA

        with self.assertRaisesMessage(ValueError, "deleted"):
            services.google_login(google_token="token")

    def test_invalid_google_token(self, mock_verify):
        mock_verify.side_effect = ValueError("Invalid token")

        with self.assertRaisesMessage(ValueError, "Invalid token"):
            services.google_login(google_token="bad")


class LogoutServiceTest(TestCase):
    def setUp(self):
        self.user, _ = create_user()

    def test_logout_blacklists_token(self):
        refresh = str(RefreshToken.for_user(self.user))

        self.assertEqual(services.logout(None, refresh), "Successfully logged out")

        with self.assertRaises(ValueError):
            services.logout(None, refresh)

    def test_logout_invalid_token(self):
        for token in ["", "not_a_token"]:
            with (
                self.subTest(token=token),
                self.assertRaisesMessage(ValueError, "Invalid or expired"),
            ):
                services.logout(None, token)


class PasswordResetServiceTest(TestCase):
    def setUp(self):
        patcher = patch("accounts.services.send_email_via_resend")
        self.mock_send = patcher.start()
        self.addCleanup(patcher.stop)

        self.user, self.account = create_user(
            email="test@example.com", username="testuser"
        )

    def request_token(self):
        """Request a reset and pull the token out of the email that was sent."""
        services.request_password_reset(email="test@example.com")
        body = self.mock_send.call_args.kwargs["body"]
        return body.split("token=")[1].split()[0]

    def test_request_reset_sends_email_and_stores_token(self):
        message = services.request_password_reset(email="test@example.com")

        self.mock_send.assert_called_once()
        self.assertEqual(self.mock_send.call_args.kwargs["to"], "test@example.com")
        self.account.refresh_from_db()
        self.assertIsNotNone(self.account.reset_token_hash)

        # Unknown emails get the same answer and no email (no account enumeration).
        self.mock_send.reset_mock()
        self.assertEqual(
            services.request_password_reset(email="nobody@example.com"), message
        )
        self.mock_send.assert_not_called()

    def test_request_reset_rate_limited_to_three_per_hour(self):
        for _ in range(4):
            services.request_password_reset(email="test@example.com")

        self.assertEqual(self.mock_send.call_count, 3)

    def test_reset_password_success_and_token_is_single_use(self):
        token = self.request_token()

        services.reset_password(token=token, new_password="NewPassword123!")

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPassword123!"))
        with self.assertRaisesMessage(ValueError, "Invalid"):
            services.reset_password(token=token, new_password="AnotherPassword123!")

    def test_reset_password_succeeds_when_confirmation_email_fails(self):
        token = self.request_token()
        self.mock_send.side_effect = EmailSendError("Resend is down")

        message = services.reset_password(token=token, new_password="NewPassword123!")

        self.assertIn("successful", message)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPassword123!"))

    def test_reset_password_expired_token(self):
        token = self.request_token()
        self.account.refresh_from_db()
        self.account.reset_token_created = timezone.now() - timedelta(minutes=16)
        self.account.save()

        with self.assertRaisesMessage(ValueError, "expired"):
            services.reset_password(token=token, new_password="NewPassword123!")

    def test_reset_password_weak_password(self):
        token = self.request_token()

        with self.assertRaisesMessage(ValueError, "validation failed"):
            services.reset_password(token=token, new_password="123")

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))
