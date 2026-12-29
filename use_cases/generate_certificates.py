from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Protocol
from uuid import UUID

from domain.models import ParticipantCompletion, TrainingSession


@dataclass
class GeneratedArtifact:
    kind: str  # "attendance_list" | "certificate"
    participant_id: Optional[UUID]
    filename: str
    content: bytes


@dataclass
class GenerateCertificatesResult:
    session_id: UUID
    tenant_id: str
    eligible_count: int
    skipped_count: int
    artifacts: List[GeneratedArtifact]


class TrainingSessionReader(Protocol):
    def get_session_by_id(
        self,
        session_id: UUID,
        tenant_id: Optional[str] = None,
    ) -> Optional[TrainingSession]: ...



class GenerateCertificatesUseCase:
    """
    Orquestra a geração de lista de presença e certificados individuais
    para os participantes aptos de uma turma NR-18.
    """

    def __init__(
        self,
        session_repository,
        render_attendance_list: Callable[[TrainingSession], bytes],
        render_certificate: Callable[[TrainingSession, ParticipantCompletion], bytes],
        storage_uploader: Optional[Callable[[str, bytes, str], str]] = None,
    ) -> None:
        self.session_repository = session_repository
        self.render_attendance_list = render_attendance_list
        self.render_certificate = render_certificate
        self.storage_uploader = storage_uploader

    @staticmethod
    def _is_eligible(participant: ParticipantCompletion) -> bool:
        return (
            participant.attendance_checked
            and participant.efficacy_approved
            and not participant.rescheduled
        )

    def execute(
        self,
        session_id: UUID,
        tenant_id: str,
    ) -> GenerateCertificatesResult:
        session = self.session_repository.get_session_by_id(
            session_id=session_id,
            tenant_id=tenant_id,
        )
        if session is None:
            raise ValueError(
                f"Turma {session_id} não encontrada para o tenant '{tenant_id}'."
            )

        artifacts: List[GeneratedArtifact] = []
        uploaded_urls: Dict[Optional[UUID], str] = {}

        # 1. Lista consolidada / de presença da turma
        attendance_bytes = self.render_attendance_list(session)
        attendance_filename = f"{tenant_id}/sessions/{session.id}/lista_presenca.pdf"
        artifacts.append(
            GeneratedArtifact(
                kind="attendance_list",
                participant_id=None,
                filename=attendance_filename,
                content=attendance_bytes,
            )
        )
        if self.storage_uploader:
            uploaded_urls[None] = self.storage_uploader(
                attendance_filename, attendance_bytes, "application/pdf"
            )

        # 2. Certificados individuais apenas para participantes aptos
        eligible: List[ParticipantCompletion] = []
        skipped = 0

        for participant in session.participants:
            if not self._is_eligible(participant):
                skipped += 1
                continue

            eligible.append(participant)
            cert_bytes = self.render_certificate(session, participant)
            cert_filename = (
                f"{tenant_id}/sessions/{session.id}/certificates/{participant.id}.pdf"
            )
            artifacts.append(
                GeneratedArtifact(
                    kind="certificate",
                    participant_id=participant.id,
                    filename=cert_filename,
                    content=cert_bytes,
                )
            )
            if self.storage_uploader:
                uploaded_urls[participant.id] = self.storage_uploader(
                    cert_filename, cert_bytes, "application/pdf"
                )

        return GenerateCertificatesResult(
            session_id=session.id,
            tenant_id=session.tenant_id,
            eligible_count=len(eligible),
            skipped_count=skipped,
            artifacts=artifacts,
        )