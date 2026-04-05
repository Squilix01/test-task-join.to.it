from django.contrib import admin

from .models import Event, EventRegistration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "date", "location", "organizer")
    search_fields = ("title", "location", "organizer__username")
    list_filter = ("location", "date")


@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "user", "registered_at")
    search_fields = ("event__title", "user__username")
    list_filter = ("registered_at",)
