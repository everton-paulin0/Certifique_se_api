from django.urls import path
from adapters.views import CourseCompletionAPIView

urlpatterns = [
    path('completions/', CourseCompletionAPIView.as_view(), name='course-completion-create'),
]