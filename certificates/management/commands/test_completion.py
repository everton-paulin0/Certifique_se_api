from datetime import date
from django.core.management.base import BaseCommand
from use_cases.register_completion import RegisterCourseCompletionUseCase
from infrastructure.repositories import DjangoCourseCompletionRepository

class Command(BaseCommand):
    help = "Testa o registro de conclusão de curso usando Clean Architecture"

    def handle(self, *args, **options):
        self.stdout.write("Iniciando teste de cadastro de conclusão de curso...")

        # Dados simulados para o teste
        data = {
            "tenant_id": "tenant-empresa-abc",
            "student_name": "Everton Paulino",
            "student_document": "12345678900",
            "student_signature": "https://storage.com/signatures/student.png",
            "instructor_name": "Arquiteto Tech",
            "instructor_document": "98765432100",
            "instructor_signature": "https://storage.com/signatures/instructor.png",
            "course_name": "APIs Seguras e Escaláveis em Arquiteturas RESTful",
            "duration_hours": 40,
            "start_date": date(2026, 10, 1),
            "end_date": date(2026, 11, 1),
        }

        try:
            repository = DjangoCourseCompletionRepository()
            use_case = RegisterCourseCompletionUseCase(repository)
            use_case.execute(data)
            
            self.stdout.write(self.style.SUCCESS("Sucesso! Conclusão de curso salva e persistida no PostgreSQL com Clean Architecture."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erro ao salvar: {str(e)}"))