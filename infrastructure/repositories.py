from domain.models import CourseCompletion
from certificates.models import PersonModel, CourseModel, CourseCompletionModel

class DjangoCourseCompletionRepository:
    def save(self, completion: CourseCompletion) -> None:
        # Busca ou cria o estudante no banco
        student_model, _ = PersonModel.objects.get_or_create(
            document=completion.student.document,
            defaults={
                "name": completion.student.name,
                "signature_url": completion.student.signature_url
            }
        )

        # Busca ou cria o instrutor no banco
        instructor_model, _ = PersonModel.objects.get_or_create(
            document=completion.instructor.document,
            defaults={
                "name": completion.instructor.name,
                "signature_url": completion.instructor.signature_url
            }
        )

        # Busca ou cria o curso no banco
        course_model, _ = CourseModel.objects.get_or_create(
            name=completion.course.name,
            defaults={
                "duration_hours": completion.course.duration_hours,
                "start_date": completion.course.start_date,
                "end_date": completion.course.end_date
            }
        )

        # Salva a conclusão do curso vinculando os modelos
        CourseCompletionModel.objects.create(
            tenant_id=completion.tenant_id,
            student=student_model,
            instructor=instructor_model,
            course=course_model
        )