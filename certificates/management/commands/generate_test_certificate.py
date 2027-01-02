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

DEFAULT_STUDENTS = [
    ("João Silva", "123.456.789-00"),
    ("Maria Oliveira", "234.567.890-11"),
    ("Pedro Santos", "345.678.901-22"),
    ("Ana Paula Souza", "456.789.012-33"),
    ("Lucas Ferreira", "567.890.123-44"),
]


def _parse_students(raw: str | None) -> list[tuple[str, str]]:
    if not raw:
        return list(DEFAULT_STUDENTS)
    parsed: list[tuple[str, str]] = []
    for chunk in raw.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        name, _, doc = chunk.partition(":")
        parsed.append((name.strip() or "Aluno", doc.strip() or "000.000.000-00"))
    return parsed or list(DEFAULT_STUDENTS)

    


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

        parser.add_argument(
            "--students",
            default=None,
            help='Lista "Nome:Doc;Nome2:Doc2" para gerar lista consolidada e N certificados',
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
            legal_basis="NR-18",
            duration_hours=6,
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 2),
            schedule_time="08:00 - 14:00",
            location="São Paulo - SP",
            program_content="Conteúdo programático de teste para NR-18.",
            instructor_name="Carlos Mendes",
            instructor_registry="111.222.333-44",
            technical_responsible_name="Carlos Mendes",
            technical_responsible_registry="111.222.333-44",
            observations="[TESTE] Geração com PostgreSQL real",
        )

        students = _parse_students(options["students"])
        ParticipantCompletionModel.objects.bulk_create(
            [
                ParticipantCompletionModel(
                    id=uuid4(),
                    training_session=session,
                    student_name=name,
                    student_document=document,
                    completion_date=date(2026, 12, 2),
                    attendance_checked=True,
                    efficacy_approved=True,
                    rescheduled=False,
                )
                for name, document in students
            ]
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

        namer = _build_artifact_namer(tenant_id, client_name)
        session_obj = repo.get_session_by_id(session.id, tenant_id=tenant_id)
        seq_counter = {"cert": 0}
        uploaded_mapping: dict[str, str] = {}

        def upload_with_client_naming(
            object_name: str, content: bytes, content_type: str
        ) -> str:
            normalized = object_name.lstrip("/")
            if normalized.endswith("/lista_presenca.pdf") or normalized == "lista_presenca.pdf":
                target_path = namer("attendance_list", session_obj, None, 0)
            else:
                seq_counter["cert"] += 1
                target_path = namer("certificate", session_obj, None, seq_counter["cert"])

            url = storage.upload_bytes(target_path, content, content_type)
            uploaded_mapping[object_name] = url
            return url

        use_case = GenerateCertificatesUseCase(
            session_repository=repo,
            render_attendance_list=render_attendance_list,
            render_certificate=render_certificate,
            storage_uploader=upload_with_client_naming,
            persist_urls=repo.save_generated_artifacts_urls,
        )

        try:
            result = use_case.execute(session_id=session.id, tenant_id=tenant_id)

            session.refresh_from_db()
            if not session.attendance_list_pdf_url:
                raise ValueError("URL da lista de presença não foi persistida no banco.")

            saved_participants = list(
                ParticipantCompletionModel.objects.filter(training_session=session).order_by(
                    "student_name"
                )
            )
            for p in saved_participants:
                if not p.certificate_pdf_url:
                    raise ValueError(
                        f"URL do certificado ausente no banco para {p.student_name}."
                    )
                rel_path = p.certificate_pdf_url.removeprefix("/media/artifacts/").lstrip("/")
                disk_file = output_dir / rel_path
                if not disk_file.exists() or disk_file.stat().st_size == 0:
                    raise ValueError(f"PDF ausente ou vazio no disco: {disk_file}")

            self.stdout.write(self.style.SUCCESS(f"Session ID: {session.id}"))
            self.stdout.write(f"Attendance URL (DB): {session.attendance_list_pdf_url}")
            for p in saved_participants:
                self.stdout.write(
                    f"Certificate URL (DB) [{p.student_name}]: {p.certificate_pdf_url} "
                    f"(generated_at={p.generated_at})"
                )
            self.stdout.write(f"Uploaded URLs: {result.uploaded_urls}")
        finally:
            if cleanup:
                ParticipantCompletionModel.objects.filter(training_session=session).delete()
                TrainingSessionModel.objects.filter(id=session.id).delete()
                self.stdout.write(
                    self.style.WARNING("Registros de teste removidos do banco.")
                )