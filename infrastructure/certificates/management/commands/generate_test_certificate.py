from datetime import date, datetime
from pathlib import Path
import re
from types import SimpleNamespace
import unicodedata
from uuid import uuid4
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand

from certificates.models import (
    CertificateTemplateModel,
    ParticipantCompletionModel,
    TrainingSessionModel,
)
from domain.models import Course, Person
from infrastructure.pdf.generator import ReportLabPDFGenerator
from infrastructure.repositories import DjangoTrainingSessionRepository
from infrastructure.storage.local_storage import LocalStorageAdapter
from use_cases.generate_certificates import GenerateCertificatesUseCase


def _slug_client(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii").lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", ascii_only).strip("_")
    return cleaned or "cliente"


def _build_artifact_namer(tenant_id: str, client_name: str):
    client_slug = _slug_client(client_name)
    stamp = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d%m%Y%H%M")

    def namer(kind: str, session, participant, seq: int) -> str:
        number = f"{seq:06d}"
        session_folder = f"{client_slug}_{session.id}"
        if kind == "attendance_list":
            return (
                f"{tenant_id}/sessions/{session_folder}/"
                f"lista_presenca_{client_slug}_{number}_{stamp}.pdf"
            )
        return (
            f"{tenant_id}/sessions/{session_folder}/certificates/"
            f"certificado_{client_slug}_{number}_{stamp}.pdf"
        )

    return namer


def _build_enrollment_data(session, participant):
    instructor = Person(
        name=session.instructor.name,
        document=getattr(session.instructor, "document", None)
        or getattr(session.instructor, "registry", "")
        or "",
        role=getattr(session.instructor, "role", ""),
        registry=getattr(session.instructor, "registry", ""),
        signature_url=getattr(session.instructor, "signature_url", None),
    )
    student = Person(
        name=participant.student.name,
        document=participant.student.document,
        role=getattr(participant.student, "role", ""),
        registry=getattr(participant.student, "registry", ""),
        signature_url=getattr(participant.student, "signature_url", None),
    )
    course = Course(
        name=session.course.name,
        duration_hours=session.course.duration_hours,
        start_date=session.course.start_date,
        end_date=session.course.end_date,
        legal_basis=getattr(session.course, "legal_basis", ""),
        schedule_time=getattr(session.course, "schedule_time", ""),
        location=getattr(session.course, "location", ""),
        program_content=getattr(session.course, "program_content", ""),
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
        client_name = options["client_name"]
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
            course_duration_hours=6,
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 2),
            instructor_name="Carlos Mendes",
            instructor_document="111.222.333-44",
            technical_responsible_name="Carlos Mendes",
            technical_responsible_document="111.222.333-44",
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
            artifact_namer=_build_artifact_namer(tenant_id, client_name),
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