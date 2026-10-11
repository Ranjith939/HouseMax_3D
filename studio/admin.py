from django.contrib import admin

from .models import DesignSession


@admin.register(DesignSession)
class DesignSessionAdmin(admin.ModelAdmin):
    list_display = ["display_title", "user", "room_type", "style", "status", "updated_at"]
    list_filter = ["status", "room_type", "style"]
    search_fields = ["title", "user__email"]
    readonly_fields = ["prompt", "provider", "error", "generation_started_at"]
