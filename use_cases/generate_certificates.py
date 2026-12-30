from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Protocol
from uuid import UUID

from domain.models import ParticipantCompletion, TrainingSession


@dataclass
class GeneratedArtifact:
    kind: str  # "attendance_list" | "certificate"
    participant_id: Optional[UUID]
    filename: str
    content: bytes
    url: Optional[str] = None


@dataclass
class GenerateCertificatesResult:
    session_id: UUID
    tenant_id: str
    eligible_count: int
    skipped_count: int
    artifacts: List[GeneratedArtifact]
    uploaded_urls: Dict[Optional[UUID], str] = field(default_factory=dict)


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
        persist_urls: Optional[
            Callable[[UUID, str, Optional[str], Dict[UUID, str]], None]
        ] = None,
    ) -> None:
        self.session_repository = session_repository
        self.render_attendance_list = render_attendance_list
        self.render_certificate = render_certificate
        self.storage_uploader = storage_uploader
        self.persist_urls = persist_urls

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
        certificate_urls: Dict[UUID, str] = {}

        # 1. Lista consolidada / de presença da turma
        attendance_bytes = self.render_attendance_list(session)
        attendance_filename = f"{tenant_id}/sessions/{session.id}/lista_presenca.pdf"
        attendance_url: Optional[str] = None

        if self.storage_uploader:
            attendance_url = self.storage_uploader(
                attendance_filename, attendance_bytes, "application/pdf"
            )
            uploaded_urls[None] = attendance_url

        artifacts.append(
            GeneratedArtifact(
                kind="attendance_list",
                participant_id=None,
                filename=attendance_filename,
                content=attendance_bytes,
                url=attendance_url,
            )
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
            cert_url: Optional[str] = None

            if self.storage_uploader:
                cert_url = self.storage_uploader(
                    cert_filename, cert_bytes, "application/pdf"
                )
                uploaded_urls[participant.id] = cert_url
                certificate_urls[participant.id] = cert_url

            artifacts.append(
                GeneratedArtifact(
                    kind="certificate",
                    participant_id=participant.id,
                    filename=cert_filename,
                    content=cert_bytes,
                    url=cert_url,
                )
            )

        # 3. Persistência das URLs geradas (quando houver upload)
        if self.storage_uploader:
            if self.persist_urls is not None:
                self.persist_urls(
                    session.id,
                    tenant_id,
                    attendance_url,
                    certificate_urls,
                )
            elif hasattr(self.session_repository, "save_generated_artifacts_urls"):
                self.session_repository.save_generated_artifacts_urls(
                    session_id=session.id,
                    tenant_id=tenant_id,
                    attendance_list_pdf_url=attendance_url,
                    certificate_pdf_urls=certificate_urls,
                )

        return GenerateCertificatesResult(
            session_id=session.id,
            tenant_id=session.tenant_id,
            eligible_count=len(eligible),
            skipped_count=skipped,
            artifacts=artifacts,
            uploaded_urls=uploaded_urls,
        )