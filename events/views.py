from django.conf import settings
from django.core.mail import send_mail
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Event, EventRegistration
from .permissions import IsOrganizerOrReadOnly
from .serializers import EventRegistrationSerializer, EventSerializer


@extend_schema(tags=["Events"])
class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.select_related("organizer").all()
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOrganizerOrReadOnly]
    filterset_fields = {
        "date": ["gte", "lte"],
        "location": ["exact", "icontains"],
    }
    search_fields = ["title", "description", "location"]
    ordering_fields = ["date", "created_at", "title"]
    ordering = ["date"]

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)

    @extend_schema(
        responses={
            201: EventRegistrationSerializer,
            400: OpenApiResponse(description="User already registered."),
        }
    )
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def register(self, request, pk=None):
        event = self.get_object()
        registration, created = EventRegistration.objects.get_or_create(
            event=event,
            user=request.user,
        )

        if not created:
            return Response(
                {"detail": "You are already registered for this event."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self._send_registration_email(event, request.user)
        serializer = EventRegistrationSerializer(registration)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        responses={
            204: OpenApiResponse(description="Unregistered successfully."),
            404: OpenApiResponse(description="Registration not found."),
        }
    )
    @action(detail=True, methods=["delete"], permission_classes=[IsAuthenticated])
    def unregister(self, request, pk=None):
        event = self.get_object()
        deleted, _ = EventRegistration.objects.filter(
            event=event,
            user=request.user,
        ).delete()

        if not deleted:
            return Response(
                {"detail": "Registration was not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses=EventRegistrationSerializer(many=True))
    @action(
        detail=False,
        methods=["get"],
        permission_classes=[IsAuthenticated],
        url_path="my-registrations",
    )
    def my_registrations(self, request):
        registrations = EventRegistration.objects.filter(user=request.user).select_related(
            "event"
        )
        serializer = EventRegistrationSerializer(registrations, many=True)
        return Response(serializer.data)

    def _send_registration_email(self, event, user):
        if not user.email:
            return

        subject = f"Registration confirmed: {event.title}"
        message = (
            f"Hello, {user.username}!\\n\\n"
            f"You have successfully registered for '{event.title}'.\\n"
            f"Date: {event.date:%Y-%m-%d %H:%M}\\n"
            f"Location: {event.location}\\n\\n"
            "See you there!"
        )

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
