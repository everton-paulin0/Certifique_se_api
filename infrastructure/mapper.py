from domain.models import Person, Course, CourseCompletion
from .models import PersonModel, CourseModel, CourseCompletionModel

class CourseCompletionMapper:
    @staticmethod
    def to_domain(model: CourseCompletionModel) -> CourseCompletion:
        return CourseCompletion(
            tenant_id=model.tenant_id,
            student=Person(
                name=model.student.name,
                document=model.student.document,
                signature_url=model.student.signature_url
            ),
            instructor=Person(
                name=model.instructor.name,
                document=model.instructor.document,
                signature_url=model.instructor.signature_url
            ),
            course=Course(
                name=model.course.name,
                duration_hours=model.course.duration_hours,
                start_date=model.course.start_date,
                end_date=model.course.end_date
            )
        )