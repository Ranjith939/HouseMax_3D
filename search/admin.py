from django.contrib import admin

from .models import SearchHistory, UserFavorite


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ["query", "category", "user", "created_at"]
    search_fields = ["query", "user__email"]


@admin.register(UserFavorite)
class UserFavoriteAdmin(admin.ModelAdmin):
    list_display = ["user", "product", "created_at"]
