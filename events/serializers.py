from rest_framework import serializers

from .models import Event, EventRegistration


class EventSerializer(serializers.ModelSerializer):
    organizer = serializers.ReadOnlyField(source="organizer.username")
    registrations_count = serializers.IntegerField(
        source="registrations.count",
        read_only=True,
    )
    is_registered = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "date",
            "location",
            "organizer",
            "registrations_count",
            "is_registered",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "organizer",
            "registrations_count",
            "is_registered",
            "created_at",
            "updated_at",
        ]

    def get_is_registered(self, obj) -> bool:
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return EventRegistration.objects.filter(event=obj, user=request.user).exists()


class EventRegistrationSerializer(serializers.ModelSerializer):
    event = serializers.PrimaryKeyRelatedField(read_only=True)
    event_title = serializers.ReadOnlyField(source="event.title")
    event_date = serializers.DateTimeField(source="event.date", read_only=True)
    event_location = serializers.ReadOnlyField(source="event.location")

    class Meta:
        model = EventRegistration
        fields = [
            "id",
            "event",
            "event_title",
            "event_date",
            "event_location",
            "registered_at",
        ]
        read_only_fields = fields
