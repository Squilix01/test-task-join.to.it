from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class AuthApiTests(APITestCase):
    def test_register_creates_user_with_hashed_password(self):
        payload = {
            "username": "new_user",
            "email": "new_user@example.com",
            "first_name": "New",
            "last_name": "User",
            "password": "StrongPass123",
        }

        response = self.client.post(reverse("user-register"), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        self.assertEqual(response.data["username"], payload["username"])

        user = User.objects.get(username=payload["username"])
        self.assertTrue(user.check_password(payload["password"]))

    def test_register_rejects_short_password(self):
        payload = {
            "username": "short_pass_user",
            "email": "short@example.com",
            "first_name": "Short",
            "last_name": "Pass",
            "password": "short",
        }

        response = self.client.post(reverse("user-register"), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_token_me_and_refresh_flow(self):
        password = "StrongPass123"
        user = User.objects.create_user(
            username="token_user",
            email="token_user@example.com",
            password=password,
            first_name="Token",
            last_name="User",
        )

        login_response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": user.username, "password": password},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_response.data)
        self.assertIn("refresh", login_response.data)

        access = login_response.data["access"]
        refresh = login_response.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me_response = self.client.get(reverse("current-user"))
        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertEqual(me_response.data["username"], user.username)

        refresh_response = self.client.post(
            reverse("token_refresh"),
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_response.data)

        wrong_type_response = self.client.post(
            reverse("token_refresh"),
            {"refresh": access},
            format="json",
        )
        self.assertEqual(wrong_type_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", wrong_type_response.data)
