from domain.models import CourseCompletion, Person, Course
from infrastructure.repositories import DjangoCourseCompletionRepository

class RegisterCourseCompletionUseCase:
    def __init__(self, repository: DjangoCourseCompletionRepository):
        self.repository = repository

    def execute(self, data: dict) -> None:
        # Validações de regra de negócio podem vir aqui
        student = Person(
            name=data["student_name"],
            document=data["student_document"],
            signature_url=data.get("student_signature")
        )

        instructor = Person(
            name=data["instructor_name"],
            document=data["instructor_document"],
            signature_url=data.get("instructor_signature")
        )

        course = Course(
            name=data["course_name"],
            duration_hours=data["duration_hours"],
            start_date=data["start_date"],
            end_date=data["end_date"]
        )

        completion = CourseCompletion(
            tenant_id=data["tenant_id"],
            student=student,
            instructor=instructor,
            course=course
        )

        # Persiste através do repositório
        self.repository.save(completion)