from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional
from uuid import UUID, uuid4
import pytest

from domain.models import Course, ParticipantCompletion, Person, TrainingSession
from use_cases.generate_certificates import GenerateCertificatesUseCase


@dataclass
class FakeSessionRepository:
    sessions: Dict[tuple[str, UUID], TrainingSession] = field(default_factory=dict)

    def get_session_by_id(
        self,
        session_id: UUID,
        tenant_id: Optional[str] = None,
    ) -> Optional[TrainingSession]:
        if tenant_id is None:
            for (_, sid), session in self.sessions.items():
                if sid == session_id:
                    return session
            return None
        return self.sessions.get((tenant_id, session_id))


def _build_session(tenant_id: str = "construtora_horizonte") -> TrainingSession:
    session_id = uuid4()
    course = Course(
        name="NR-18",
        duration_hours=6,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        legal_basis="Portaria SEPRT 3.733/2020",
    )
    instructor = Person(name="Carlos Mendes", document="", role="TST")

    apto = ParticipantCompletion(
        id=uuid4(),
        student=Person(name="João Silva", document="123.456.789-00"),
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=True,
        rescheduled=False,
    )
    reprovado = ParticipantCompletion(
        id=uuid4(),
        student=Person(name="Marcos Lima", document="234.567.890-11"),
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=False,
        rescheduled=False,
    )
    reagendado = ParticipantCompletion(
        id=uuid4(),
        student=Person(name="Rafael Souza", document="345.678.901-22"),
        completion_date=date(2026, 12, 2),
        attendance_checked=False,
        efficacy_approved=False,
        rescheduled=True,
    )

    return TrainingSession(
        id=session_id,
        tenant_id=tenant_id,
        template_id=uuid4(),
        course=course,
        instructor=instructor,
        technical_responsible=instructor,
        participants=[apto, reprovado, reagendado],
    )


def test_generate_certificates_filters_eligible_participants():
    session = _build_session()
    repo = FakeSessionRepository(sessions={(session.tenant_id, session.id): session})
    uploaded: List[str] = []

    use_case = GenerateCertificatesUseCase(
        session_repository=repo,
        render_attendance_list=lambda _s: b"%PDF-lista",
        render_certificate=lambda _s, p: f"%PDF-{p.student.name}".encode(),
        storage_uploader=lambda path, _content, _mime: uploaded.append(path) or f"https://blob/{path}",
    )

    result = use_case.execute(session_id=session.id, tenant_id=session.tenant_id)

    assert result.eligible_count == 1
    assert result.skipped_count == 2
    assert len(result.artifacts) == 2  # 1 lista de presença + 1 certificado apto
    assert len(uploaded) == 2


def test_generate_certificates_respects_tenant_isolation():
    session = _build_session(tenant_id="tenant_a")
    repo = FakeSessionRepository(sessions={(session.tenant_id, session.id): session})

    use_case = GenerateCertificatesUseCase(
        session_repository=repo,
        render_attendance_list=lambda _s: b"%PDF-lista",
        render_certificate=lambda _s, _p: b"%PDF-cert",
    )

    with pytest.raises(ValueError, match="tenant_b"):
        use_case.execute(session_id=session.id, tenant_id="tenant_b")