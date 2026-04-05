from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Event, EventRegistration


class EventApiTests(APITestCase):
    def setUp(self):
        self.password = "StrongPass123"

        self.organizer = User.objects.create_user(
            username="organizer_user",
            email="organizer@example.com",
            password=self.password,
        )
        self.attendee = User.objects.create_user(
            username="attendee_user",
            email="attendee@example.com",
            password=self.password,
        )

    def _auth_client(self, username):
        client = APIClient()
        login_response = client.post(
            reverse("token_obtain_pair"),
            {"username": username, "password": self.password},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login_response.data['access']}"
        )
        return client

    def _create_event(self):
        return Event.objects.create(
            title="Django Meetup",
            description="API and architecture talks",
            date=timezone.now() + timedelta(days=7),
            location="Kyiv",
            organizer=self.organizer,
        )

    def test_events_list_is_public(self):
        self._create_event()

        response = self.client.get(reverse("events-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_event_creation_requires_authentication(self):
        payload = {
            "title": "Public Event",
            "description": "Should require auth",
            "date": (timezone.now() + timedelta(days=10)).isoformat(),
            "location": "Lviv",
        }

        unauthorized_response = self.client.post(
            reverse("events-list"),
            payload,
            format="json",
        )
        self.assertEqual(unauthorized_response.status_code, status.HTTP_401_UNAUTHORIZED)

        organizer_client = self._auth_client(self.organizer.username)
        authorized_response = organizer_client.post(
            reverse("events-list"),
            payload,
            format="json",
        )
        self.assertEqual(authorized_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(authorized_response.data["organizer"], self.organizer.username)

    def test_only_organizer_can_update_or_delete_event(self):
        event = self._create_event()
        organizer_client = self._auth_client(self.organizer.username)
        attendee_client = self._auth_client(self.attendee.username)

        attendee_patch = attendee_client.patch(
            reverse("events-detail", args=[event.id]),
            {"location": "Odesa"},
            format="json",
        )
        self.assertEqual(attendee_patch.status_code, status.HTTP_403_FORBIDDEN)

        organizer_patch = organizer_client.patch(
            reverse("events-detail", args=[event.id]),
            {"location": "Odesa"},
            format="json",
        )
        self.assertEqual(organizer_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(organizer_patch.data["location"], "Odesa")

        attendee_delete = attendee_client.delete(reverse("events-detail", args=[event.id]))
        self.assertEqual(attendee_delete.status_code, status.HTTP_403_FORBIDDEN)

        organizer_delete = organizer_client.delete(reverse("events-detail", args=[event.id]))
        self.assertEqual(organizer_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Event.objects.filter(id=event.id).exists())

    def test_event_registration_and_unregistration_flow(self):
        event = self._create_event()
        attendee_client = self._auth_client(self.attendee.username)

        register_url = reverse("events-register", args=[event.id])
        unregister_url = reverse("events-unregister", args=[event.id])

        register_response = attendee_client.post(register_url, format="json")
        self.assertEqual(register_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            EventRegistration.objects.filter(event=event, user=self.attendee).exists()
        )

        duplicate_response = attendee_client.post(register_url, format="json")
        self.assertEqual(duplicate_response.status_code, status.HTTP_400_BAD_REQUEST)

        my_registrations_response = attendee_client.get(reverse("events-my-registrations"))
        self.assertEqual(my_registrations_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(my_registrations_response.data), 1)

        unregister_response = attendee_client.delete(unregister_url)
        self.assertEqual(unregister_response.status_code, status.HTTP_204_NO_CONTENT)

        missing_unregister_response = attendee_client.delete(unregister_url)
        self.assertEqual(missing_unregister_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_event_search_filter_and_ordering(self):
        Event.objects.create(
            title="Python Conference",
            description="Python talks",
            date=timezone.now() + timedelta(days=10),
            location="Kyiv",
            organizer=self.organizer,
        )
        Event.objects.create(
            title="JavaScript Meetup",
            description="Frontend talks",
            date=timezone.now() + timedelta(days=5),
            location="Lviv",
            organizer=self.organizer,
        )

        search_response = self.client.get(reverse("events-list"), {"search": "python"})
        self.assertEqual(search_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(search_response.data), 1)
        self.assertEqual(search_response.data[0]["title"], "Python Conference")

        filter_response = self.client.get(
            reverse("events-list"),
            {"location__icontains": "lv"},
        )
        self.assertEqual(filter_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filter_response.data), 1)
        self.assertEqual(filter_response.data[0]["location"], "Lviv")

        ordering_response = self.client.get(reverse("events-list"), {"ordering": "-date"})
        self.assertEqual(ordering_response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(
            ordering_response.data[0]["date"],
            ordering_response.data[1]["date"],
        )
