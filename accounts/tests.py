from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class AuthTests(APITestCase):
    def setUp(self):
        self.register_url = reverse("register")
        self.token_url = reverse("token_obtain_pair")
        self.refresh_url = reverse("token_refresh")
        self.me_url = reverse("me")
        self.payload = {
            "username": "ivan",
            "email": "ivan@example.com",
            "password": "StrongPass123",
        }

    def test_register(self):
        response = self.client.post(self.register_url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="ivan")
        self.assertEqual(user.role, User.Role.USER)
        self.assertTrue(user.check_password("StrongPass123"))

    def test_register_ignores_role(self):
        # нельзя сделать себя менеджером через регистрацию
        response = self.client.post(self.register_url, {**self.payload, "role": "manager"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username="ivan").role, User.Role.USER)

    def test_register_duplicate_email(self):
        self.client.post(self.register_url, self.payload)
        response = self.client.post(
            self.register_url,
            {**self.payload, "username": "ivan2", "email": "IVAN@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_register_weak_password(self):
        response = self.client.post(self.register_url, {**self.payload, "password": "123"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_login_refresh_and_me(self):
        self.client.post(self.register_url, self.payload)

        response = self.client.post(
            self.token_url, {"username": "ivan", "password": "StrongPass123"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access, refresh = response.data["access"], response.data["refresh"]

        response = self.client.post(self.refresh_url, {"refresh": refresh})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

        response = self.client.get(self.me_url, HTTP_AUTHORIZATION=f"Bearer {access}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "ivan")
        self.assertEqual(response.data["role"], "user")

    def test_login_wrong_password(self):
        self.client.post(self.register_url, self.payload)
        response = self.client.post(self.token_url, {"username": "ivan", "password": "wrong"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_requires_auth(self):
        response = self.client.get(self.me_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
