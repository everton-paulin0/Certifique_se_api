import uuid
from django.db import models

class PersonModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    document = models.CharField(max_length=50, unique=True)
    signature_url = models.URLField(blank=True, null=True)

    class Meta:
        db_table = "persons"

class CourseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    duration_hours = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        db_table = "courses"

class CourseCompletionModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.CharField(max_length=100) # Suporte a multitenancy
    student = models.ForeignKey(PersonModel, on_delete=models.CASCADE, related_name="student_completions")
    instructor = models.ForeignKey(PersonModel, on_delete=models.CASCADE, related_name="instructor_completions")
    course = models.ForeignKey(CourseModel, on_delete=models.CASCADE)

    class Meta:
        db_table = "course_completions"