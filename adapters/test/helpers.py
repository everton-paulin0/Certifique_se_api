from datetime import date
from typing import Dict, List, Optional, Tuple
from uuid import UUID, uuid4

from domain.models import (
    Course,
    ParticipantCompletion,
    Person,
    TrainingSession,
)


def build_training_session(
    tenant_id: str = "tenant_a",
    session_id: Optional[UUID] = None,
    template_id: Optional[UUID] = None,
) -> TrainingSession:
    instructor = Person(
        name="Carlos Mendes",
        document="111.222.333-44",
        signature_url="https://example.com/signatures/instructor.png",
    )
    course = Course(
        name="NR-18",
        duration_hours=6,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
    )
    participant_eligible = ParticipantCompletion(
        id=uuid4(),
        student=Person(
            name="João Silva",
            document="123.456.789-00",
            signature_url="https://example.com/signatures/joao.png",
        ),
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=True,
        rescheduled=False,
    )
    participant_ineligible = ParticipantCompletion(
        id=uuid4(),
        student=Person(
            name="Marcos Lima",
            document="234.567.890-11",
        ),
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=False,
        rescheduled=False,
    )

    return TrainingSession(
        id=session_id or uuid4(),
        tenant_id=tenant_id,
        template_id=template_id or uuid4(),
        course=course,
        instructor=instructor,
        technical_responsible=instructor,
        participants=[participant_eligible, participant_ineligible],
    )


class FakeSessionRepositoryWithPersistence:
    def __init__(
        self,
        sessions: Optional[Dict[Tuple[str, UUID], TrainingSession]] = None,
    ) -> None:
        self.sessions: Dict[Tuple[str, UUID], TrainingSession] = sessions or {}
        self.persistence_calls: List[dict] = []

    def get_session_by_id(
        self,
        session_id: UUID,
        tenant_id: Optional[str] = None,
    ) -> Optional[TrainingSession]:
        if tenant_id is not None:
            return self.sessions.get((tenant_id, session_id))
        for (_, sid), session in self.sessions.items():
            if sid == session_id:
                return session
        return None

    def save_generated_artifacts_urls(
        self,
        session_id: UUID,
        tenant_id: str,
        attendance_list_pdf_url: Optional[str],
        certificate_pdf_urls: Dict[UUID, str],
    ) -> None:
        if (tenant_id, session_id) not in self.sessions:
            raise ValueError(
                f"Turma {session_id} não encontrada para o tenant '{tenant_id}'."
            )
        self.persistence_calls.append(
            {
                "session_id": session_id,
                "tenant_id": tenant_id,
                "attendance_list_pdf_url": attendance_list_pdf_url,
                "certificate_pdf_urls": dict(certificate_pdf_urls),
            }
        )