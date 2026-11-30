from django.contrib import admin

from .models import EditorialAudit, Question, QuestionOption, QuestionReview, QuestionSource, Topic


class OptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Read-mostly: status changes must go through the API workflow so audit + invariants apply."""

    list_display = ("id", "subject", "year", "status", "revision")
    list_filter = ("status", "subject", "year")
    readonly_fields = ("status", "revision", "published_at", "created_by")
    inlines = [OptionInline]

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(EditorialAudit)
class EditorialAuditAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "question", "actor")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(Topic)
admin.site.register(QuestionSource)
admin.site.register(QuestionReview)
