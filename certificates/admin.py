from django.contrib import admin
from .models import PersonModel, CourseModel, CourseCompletionModel

admin.site.register(PersonModel)
admin.site.register(CourseModel)
admin.site.register(CourseCompletionModel)


