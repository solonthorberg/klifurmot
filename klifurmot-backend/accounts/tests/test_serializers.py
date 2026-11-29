from datetime import date, timedelta
from typing import Any, ClassVar

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.serializers import Serializer

from accounts.models import Country
from accounts.serializers import LoginSerializer, RegisterSerializer

MISSING = object()


class SerializerTestCase(TestCase):
    serializer_class: type[Serializer] = LoginSerializer
    valid_data: ClassVar[dict[str, Any]] = {}

    def serialize(self, **overrides):
        data = {**self.valid_data, **overrides}
        data = {k: v for k, v in data.items() if v is not MISSING}
        return self.serializer_class(data=data)

    def assert_valid(self, **overrides):
        serializer = self.serialize(**overrides)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        return serializer.validated_data

    def assert_invalid(self, field, *values):
        """Every value in `values`, put into `field`, must fail on that field."""
        for value in values:
            with self.subTest(field=field, value=value):
                serializer = self.serialize(**{field: value})
                self.assertFalse(serializer.is_valid())
                self.assertIn(field, serializer.errors)


class LoginSerializerTest(SerializerTestCase):
    serializer_class = LoginSerializer
    valid_data: ClassVar[dict[str, Any]] = {
        "email": "mundi@gmail.com",
        "password": "secretpassword123",
    }

    def test_valid_and_email_lowercased(self):
        data = self.assert_valid(email="Mundi@Gmail.COM")
        self.assertEqual(data["email"], "mundi@gmail.com")

    def test_invalid_fields(self):
        self.assert_invalid("email", MISSING, "", "   ")
        self.assert_invalid("password", MISSING, "")


class RegisterSerializerTest(SerializerTestCase):
    serializer_class = RegisterSerializer
    valid_data: ClassVar[dict[str, Any]] = {
        "full_name": "Gudmundur Freyr Arnarson",
        "username": "Mundi",
        "email": "mundi@gmail.com",
        "password": "secretpassword123",
        "password2": "secretpassword123",
        "gender": "KK",
        "date_of_birth": "1990-01-15",
        "nationality": "IS",
    }

    def setUp(self):
        Country.objects.create(
            country_code="IS", name_en="Iceland", name_local="Ísland"
        )

    def test_valid_data(self):
        data = self.assert_valid()

        self.assertEqual(data["username"], "Mundi")
        self.assertNotIn("password2", data)
        self.assertNotIn("height_cm", data)
        self.assertNotIn("wingspan_cm", data)

    def test_valid_data_with_optional_fields(self):
        data = self.assert_valid(height_cm=180, wingspan_cm=185)

        self.assertEqual(data["height_cm"], 180)
        self.assertEqual(data["wingspan_cm"], 185)

    def test_values_are_normalized(self):
        data = self.assert_valid(
            full_name="  Mundi Freyr  ",
            username="  mundi  ",
            email="Mundi@Gmail.COM",
            nationality="is",
        )

        self.assertEqual(data["full_name"], "Mundi Freyr")
        self.assertEqual(data["username"], "mundi")
        self.assertEqual(data["email"], "mundi@gmail.com")
        self.assertEqual(data["nationality"], "IS")

    def test_valid_choices(self):
        usernames = [
            "mundi123",
            "mundi.freyr",
            "mundi@mundi",
            "mundi+freyr",
            "mundi-freyr",
            "mundi_freyr",
        ]
        for username in usernames:
            with self.subTest(username=username):
                self.assert_valid(username=username)

        for gender in ["KK", "KVK"]:
            with self.subTest(gender=gender):
                self.assert_valid(gender=gender)

    def test_invalid_fields(self):
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        self.assert_invalid("full_name", MISSING, "", "   ", "AB", "A" * 101)
        self.assert_invalid("username", MISSING, "", "   ", "ab", "a" * 151, "Mundi !")
        self.assert_invalid(
            "email",
            MISSING,
            "",
            "   ",
            "notanemail",
            "missing@domain",
            "@nodomain.com",
            "no@.com",
            "a" * 250 + "@test.com",
        )
        self.assert_invalid("gender", MISSING, "INVALID", "   ")
        self.assert_invalid("date_of_birth", MISSING, "not-a-date", tomorrow)
        self.assert_invalid("nationality", MISSING, "", "XX", "USA")
        self.assert_invalid("height_cm", -1, 301)
        self.assert_invalid("wingspan_cm", -1, 301)

    def test_invalid_passwords(self):
        self.assert_invalid("password2", MISSING, "DifferentPass123")

        for password in [MISSING, "Pass1", "a" * 129]:
            with self.subTest(password=password):
                serializer = self.serialize(password=password, password2=password)
                self.assertFalse(serializer.is_valid())
                self.assertIn("password", serializer.errors)

    def test_duplicate_username_and_email_case_insensitive(self):
        User.objects.create_user(
            username="mundi", email="mundi@gmail.com", password="pass"
        )

        self.assert_invalid("username", "mundi", "MUNDI")
        self.assert_invalid("email", "mundi@gmail.com", "MUNDI@GMAIL.COM")
