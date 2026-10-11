from django.contrib import admin

from .models import DesignConsultation


@admin.register(DesignConsultation)
class DesignConsultationAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "room_type", "budget", "status", "created_at"]
    list_filter = ["status", "room_type", "style"]
    list_editable = ["status"]
    search_fields = ["name", "email", "message"]
