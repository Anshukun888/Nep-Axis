"""The admin: the owner's dashboard on the first page, and every table to add, change, delete and export."""

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html


class OfficeAdminSite(admin.AdminSite):
    site_header = site_title = "Nep-Axis office"
    index_title = "Settings"

    def login(self, request, extra_context=None):
        from .forms import LimitedLoginForm  # The models are not ready when this file loads.

        self.login_form = LimitedLoginForm
        return super().login(request, extra_context)

    def index(self, request, extra_context=None):
        from .stats import dashboard  # The models are not ready when this file loads.

        context = extra_context or {}
        if request.user.is_superuser:  # Income is for the owner only.
            context = {"title": "Dashboard", "dashboard": dashboard(request.GET.get("period"))} | context
        return super().index(request, context)

    def get_urls(self):
        return [path("export/", self.admin_view(self.export), name="export"), *super().get_urls()]

    def export(self, request):
        """Everything in one Excel file. It holds customer details, so it is for the owner only."""
        from .export import build_workbook

        if not request.user.is_superuser:
            raise PermissionDenied
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="nep-axis-{timezone.localdate()}.xlsx"'
        build_workbook().save(response)
        return response


class OfficeModelAdmin(admin.ModelAdmin):
    """A list with an Edit and a Delete button on every row."""

    def get_list_display(self, request):
        buttons = []
        if self.has_change_permission(request):
            buttons.append("edit_button")
        if self.has_delete_permission(request):
            buttons.append("delete_button")
        first, *others = super().get_list_display(request)
        return [first, *buttons, *others]  # Near the front, so nobody has to scroll to find them

    def _button(self, item, action, label):
        url = reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_{action}", args=[item.pk])
        return format_html('<a class="row-btn {}" href="{}" aria-label="{} {}">{}</a>', action, url, label, item, label)

    @admin.display(description="edit")
    def edit_button(self, item):
        return self._button(item, "change", "Edit")

    @admin.display(description="delete")
    def delete_button(self, item):
        return self._button(item, "delete", "Delete")
