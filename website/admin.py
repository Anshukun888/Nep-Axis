from django.contrib import admin

from .models import Promise


@admin.register(Promise)
class PromiseAdmin(admin.ModelAdmin):
    list_display = ["title", "active", "order"]
    list_editable = ["active", "order"]
    list_filter = ["active"]
    search_fields = ["title", "text"]
