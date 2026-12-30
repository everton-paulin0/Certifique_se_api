from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Protocol
from uuid import UUID

from domain.models import ParticipantCompletion, TrainingSession


@dataclass(frozen=True)
class ArtifactUploadResult:
    blob_path: str
    url: str


class TrainingSessionRepository(Protocol):
    def get_session_by_id(
        self,
        session_id: UUID,
        tenant_id: Optional[str] = None,
    ) -> Optional[TrainingSession]: ...

    def save_generated_artifacts_urls(
        self,
        session_id: UUID,
        tenant_id: str,
        attendance_list_pdf_url: Optional[str],
        certificate_pdf_urls: Dict[UUID, str],
    ) -> None: ...


class DocumentRenderer(Protocol):
    def render_attendance_list(self, session: TrainingSession) -> bytes: ...

    def render_certificate(
        self,
        session: TrainingSession,
        participant: ParticipantCompletion,
    ) -> bytes: ...


class BlobStorageAdapter(Protocol):
    def upload_bytes(
        self,
        blob_path: str,
        content: bytes,
        content_type: str,
    ) -> str: ...