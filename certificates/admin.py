from django.contrib import admin
from .models import (
    CertificateTemplateModel,
    ParticipantCompletionModel,
    TrainingSessionModel,
)


@admin.register(CertificateTemplateModel)
class CertificateTemplateAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "tenant_id", "is_default", "created_at")
    list_filter = ("tenant_id", "is_default")
    search_fields = ("code", "name", "tenant_id")


class ParticipantCompletionInline(admin.TabularInline):
    model = ParticipantCompletionModel
    extra = 1
    fields = (
        "student_name",
        "student_document",
        "job_role",
        "attendance_checked",
        "efficacy_approved",
        "rescheduled",
        "completion_date",
        "certificate_pdf_url",
    )
    readonly_fields = ("certificate_pdf_url",)


@admin.register(TrainingSessionModel)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = (
        "course_name",
        "tenant_id",
        "location",
        "end_date",
        "duration_hours",
        "instructor_name",
    )
    list_filter = ("tenant_id", "end_date", "template")
    search_fields = (
        "course_name",
        "instructor_name",
        "technical_responsible_name",
        "location",
    )
    inlines = [ParticipantCompletionInline]


@admin.register(ParticipantCompletionModel)
class ParticipantCompletionAdmin(admin.ModelAdmin):
    list_display = (
        "student_name",
        "student_document",
        "job_role",
        "training_session",
        "attendance_checked",
        "efficacy_approved",
        "rescheduled",
        "completion_date",
    )
    list_filter = (
        "attendance_checked",
        "efficacy_approved",
        "rescheduled",
        "completion_date",
    )
    search_fields = (
        "student_name",
        "student_document",
        "training_session__course_name",
    )