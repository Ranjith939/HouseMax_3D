from django.contrib import admin

from .models import DesignConsultation


@admin.register(DesignConsultation)
class DesignConsultationAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "room_type", "budget", "status", "created_at"]
    list_filter = ["status", "room_type", "style"]
    list_editable = ["status"]
    search_fields = ["name", "email", "message"]


from .models import Enquiry  # noqa: E402


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ["subject", "name", "email", "enquiry_type", "status", "created_at"]
    list_filter = ["status", "enquiry_type"]
    list_editable = ["status"]
    search_fields = ["subject", "name", "email", "message"]
