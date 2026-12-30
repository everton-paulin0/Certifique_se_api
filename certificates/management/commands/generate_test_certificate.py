from datetime import date
from pathlib import Path
from uuid import uuid4

from django.core.management.base import BaseCommand

from certificates.models import (
    CertificateTemplateModel,
    ParticipantCompletionModel,
    TrainingSessionModel,
)

from infrastructure.repositories import DjangoTrainingSessionRepository
from infrastructure.storage.local_storage import LocalStorageAdapter
from use_cases.generate_certificates import GenerateCertificatesUseCase

from types import SimpleNamespace

from domain.models import Course, Person
from infrastructure.pdf.generator import ReportLabPDFGenerator



def _build_enrollment_data(session, participant):
    instructor = Person(
        name=session.instructor.name,
        document=session.instructor.document or session.instructor.registry or "",
        role=session.instructor.role,
        registry=session.instructor.registry,
        signature_url=session.instructor.signature_url,
    )
    student = Person(
        name=participant.student.name,
        document=participant.student.document,
        role=participant.student.role,
        registry=participant.student.registry,
        signature_url=participant.student.signature_url,
    )
    course = Course(
        name=session.course.name,
        duration_hours=session.course.duration_hours,
        start_date=session.course.start_date,
        end_date=session.course.end_date,
        legal_basis=session.course.legal_basis,
        schedule_time=session.course.schedule_time,
        location=session.course.location,
        program_content=session.course.program_content,
    )
    return SimpleNamespace(
        tenant_id=session.tenant_id,
        student=student,
        course=course,
        instructor=instructor,
    )


class Command(BaseCommand):
    help = "Gera um certificado de teste gravando turma, participante e URLs no PostgreSQL."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", default="tenant_teste", help="Tenant ID para o teste")
        parser.add_argument(
            "--client-name",
            default="teste",
            help="Nome do cliente para pasta da sessão e nomes dos PDFs",
        )
        parser.add_argument(
            "--output-dir",
            default="tmp_artifacts",
            help="Diretório base para salvar os PDFs gerados",
        )
        parser.add_argument(
            "--cleanup",
            action="store_true",
            help="Remove os registros de teste do banco ao final",
        )

    def handle(self, *args, **options):
        tenant_id = options["tenant"]
        output_dir = Path(options["output_dir"])
        cleanup = options["cleanup"]

        template, _ = CertificateTemplateModel.objects.get_or_create(
            tenant_id=tenant_id,
            code="TEST_DEFAULT",
            defaults={
                "name": "Template Teste PostgreSQL",
                "is_default": True,
            },
        )

        session = TrainingSessionModel.objects.create(
            id=uuid4(),
            tenant_id=tenant_id,
            template=template,
            course_name="NR-18 (Teste Real)",
            duration_hours=6,
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 2),
            location="São Paulo - SP",
            program_content="Conteúdo programático de teste.",
            instructor_name="Carlos Mendes",
            instructor_registry="CREA-SP 123456",
            technical_responsible_name="Carlos Mendes",
            technical_responsible_registry="CREA-SP 123456",
            observations="[TESTE] Geração com PostgreSQL real",
        )

        participant = ParticipantCompletionModel.objects.create(
            id=uuid4(),
            training_session=session,
            student_name="João Silva",
            student_document="123.456.789-00",
            completion_date=date(2026, 12, 2),
            attendance_checked=True,
            efficacy_approved=True,
            rescheduled=False,
        )

        repo = DjangoTrainingSessionRepository()
        storage = LocalStorageAdapter(base_dir=output_dir, base_url="/media/artifacts")
        pdf_generator = ReportLabPDFGenerator()

        def render_attendance_list(session_domain) -> bytes:
            enrollments = [
                _build_enrollment_data(session_domain, p)
                for p in session_domain.participants
            ]
            return pdf_generator.generate_students_list_pdf(enrollments).getvalue()

        def render_certificate(session_domain, participant_domain) -> bytes:
            enrollment = _build_enrollment_data(session_domain, participant_domain)
            return pdf_generator.generate_individual_certificate_pdf(enrollment).getvalue()

        use_case = GenerateCertificatesUseCase(
            session_repository=repo,
            render_attendance_list=render_attendance_list,
            render_certificate=render_certificate,
            storage_uploader=storage.upload_bytes,
        )

        try:
            result = use_case.execute(session_id=session.id, tenant_id=tenant_id)

            session.refresh_from_db()
            participant.refresh_from_db()

            self.stdout.write(self.style.SUCCESS(f"Session ID: {session.id}"))
            self.stdout.write(f"Attendance URL (DB): {session.attendance_list_pdf_url}")
            self.stdout.write(f"Certificate URL (DB): {participant.certificate_pdf_url}")
            self.stdout.write(f"Generated at (DB): {participant.generated_at}")
            self.stdout.write(f"Uploaded URLs: {result.uploaded_urls}")
        finally:
            if cleanup:
                ParticipantCompletionModel.objects.filter(id=participant.id).delete()
                TrainingSessionModel.objects.filter(id=session.id).delete()
                self.stdout.write(self.style.WARNING("Registros de teste removidos do banco."))
