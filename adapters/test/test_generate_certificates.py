from pathlib import Path
import pytest

from adapters.test.helpers import (
    FakeSessionRepositoryWithPersistence,
    build_training_session as _build_session,
)
from infrastructure.storage.local_storage import LocalStorageAdapter
from use_cases.generate_certificates import GenerateCertificatesUseCase


def test_local_storage_blocks_path_traversal(tmp_path: Path):
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")

    with pytest.raises(ValueError, match="fora do diretório base"):
        adapter.upload_bytes("../../outside.pdf", b"%PDF-1.4", "application/pdf")


def test_local_storage_with_use_case(tmp_path: Path):
    session = _build_session(tenant_id="tenant_local")
    repo = FakeSessionRepositoryWithPersistence(
        sessions={(session.tenant_id, session.id): session}
    )
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")

    use_case = GenerateCertificatesUseCase(
        session_repository=repo,
        render_attendance_list=lambda _s: b"%PDF-lista",
        render_certificate=lambda _s, p: f"%PDF-{p.student.name}".encode(),
        storage_uploader=adapter.upload_bytes,
    )

    result = use_case.execute(session_id=session.id, tenant_id=session.tenant_id)

    expected_attendance = (
        tmp_path / "tenant_local" / "sessions" / str(session.id) / "lista_presenca.pdf"
    )
    assert expected_attendance.exists()
    assert result.uploaded_urls[None].endswith("/lista_presenca.pdf")
    assert len(repo.persistence_calls) == 1

from pathlib import Path
import pytest

from adapters.test.helpers import (
    FakeSessionRepositoryWithPersistence,
    build_training_session as _build_session,
)
from infrastructure.storage.local_storage import LocalStorageAdapter
from use_cases.generate_certificates import GenerateCertificatesUseCase


def test_local_storage_blocks_path_traversal(tmp_path: Path):
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")

    with pytest.raises(ValueError, match="fora do diretório base"):
        adapter.upload_bytes("../../outside.pdf", b"%PDF-1.4", "application/pdf")


def test_local_storage_with_use_case(tmp_path: Path):
    session = _build_session(tenant_id="tenant_local")
    repo = FakeSessionRepositoryWithPersistence(
        sessions={(session.tenant_id, session.id): session}
    )
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")

    use_case = GenerateCertificatesUseCase(
        session_repository=repo,
        render_attendance_list=lambda _s: b"%PDF-lista",
        render_certificate=lambda _s, p: f"%PDF-{p.student.name}".encode(),
        storage_uploader=adapter.upload_bytes,
    )

    result = use_case.execute(session_id=session.id, tenant_id=session.tenant_id)

    expected_attendance = (
        tmp_path / "tenant_local" / "sessions" / str(session.id) / "lista_presenca.pdf"
    )
    assert expected_attendance.exists()
    assert result.uploaded_urls[None].endswith("/lista_presenca.pdf")
    assert len(repo.persistence_calls) == 1    