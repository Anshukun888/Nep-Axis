from django.contrib import admin

from office.admin_site import OfficeModelAdmin

from .models import CleaningType, JobPhoto, Post, Promise, Question, Review


@admin.register(Promise)
class PromiseAdmin(OfficeModelAdmin):
    list_display = ["title", "active", "order"]
    list_editable = ["active", "order"]
    list_filter = ["active"]
    search_fields = ["title", "text"]


@admin.register(CleaningType)
class CleaningTypeAdmin(OfficeModelAdmin):
    list_display = ["name", "service", "small_price", "average_price", "large_price", "time", "active", "order"]
    list_editable = ["small_price", "average_price", "large_price", "time", "active", "order"]
    list_filter = ["service", "active", "from_calculator"]
    search_fields = ["name", "description"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Review)
class ReviewAdmin(OfficeModelAdmin):
    list_display = ["name", "rating", "about", "real_customer", "active", "order"]
    list_editable = ["active", "order"]
    list_filter = ["real_customer", "active", "rating"]
    search_fields = ["name", "text", "about"]


@admin.register(Question)
class QuestionAdmin(OfficeModelAdmin):
    list_display = ["question", "on_home", "active", "order"]
    list_editable = ["on_home", "active", "order"]
    list_filter = ["active", "on_home"]
    search_fields = ["question", "answer"]


@admin.register(Post)
class PostAdmin(OfficeModelAdmin):
    list_display = ["title", "published", "date"]
    list_filter = ["published"]
    search_fields = ["title", "summary", "text"]

    # The slug is the address of the post, so it is fixed once saved.
    def get_readonly_fields(self, request, obj=None):
        return ["slug"] if obj else []

    def get_prepopulated_fields(self, request, obj=None):
        return {} if obj else {"slug": ["title"]}


@admin.register(JobPhoto)
class JobPhotoAdmin(OfficeModelAdmin):
    list_display = ["title", "service", "customer_agreed", "active", "order"]
    list_editable = ["active", "order"]
    list_filter = ["customer_agreed", "active", "service"]
    search_fields = ["title"]
