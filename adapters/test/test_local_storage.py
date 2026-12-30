from datetime import date
from pathlib import Path
from typing import Dict, Optional, Tuple
from uuid import UUID, uuid4
import pytest

from domain.models import Course, ParticipantCompletion, Person, TrainingSession
from infrastructure.storage.local_storage import LocalStorageAdapter
from use_cases.generate_certificates import GenerateCertificatesUseCase


class _FakeRepo:
    def __init__(self, sessions: Dict[Tuple[str, UUID], TrainingSession]) -> None:
        self.sessions = sessions
        self.persistence_calls = []

    def get_session_by_id(self, session_id: UUID, tenant_id: Optional[str] = None):
        if tenant_id is not None:
            return self.sessions.get((tenant_id, session_id))
        return None

    def save_generated_artifacts_urls(
        self,
        session_id: UUID,
        tenant_id: str,
        attendance_list_pdf_url: Optional[str],
        certificate_pdf_urls: Dict[UUID, str],
    ) -> None:
        self.persistence_calls.append(
            (session_id, tenant_id, attendance_list_pdf_url, certificate_pdf_urls)
        )


def _session(tenant_id: str = "tenant_local") -> TrainingSession:
    instructor = Person(name="Instrutor", document="111.222.333-44")
    course = Course(
        name="NR-18",
        duration_hours=6,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
    )
    student = ParticipantCompletion(
        id=uuid4(),
        student=Person(name="Aluno", document="123.456.789-00"),
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=True,
        rescheduled=False,
    )
    return TrainingSession(
        id=uuid4(),
        tenant_id=tenant_id,
        template_id=uuid4(),
        course=course,
        instructor=instructor,
        technical_responsible=instructor,
        participants=[student],
    )


def test_local_storage_blocks_path_traversal(tmp_path: Path):
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")
    with pytest.raises(ValueError, match="fora do diretório base"):
        adapter.upload_bytes("../../outside.pdf", b"%PDF-1.4", "application/pdf")


def test_local_storage_with_use_case(tmp_path: Path):
    session = _session("tenant_local")
    repo = _FakeRepo({(session.tenant_id, session.id): session})
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")

    use_case = GenerateCertificatesUseCase(
        session_repository=repo,
        render_attendance_list=lambda _s: b"%PDF-lista",
        render_certificate=lambda _s, p: f"%PDF-{p.student.name}".encode(),
        storage_uploader=adapter.upload_bytes,
    )

    result = use_case.execute(session_id=session.id, tenant_id=session.tenant_id)
    expected = tmp_path / "tenant_local" / "sessions" / str(session.id) / "lista_presenca.pdf"
    assert expected.exists()
    assert result.uploaded_urls[None].endswith("/lista_presenca.pdf")
    assert len(repo.persistence_calls) == 1