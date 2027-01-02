import importlib.util
from pathlib import Path
from uuid import uuid4
import pytest

from adapters.test.helpers import (
    FakeSessionRepositoryWithPersistence,
    build_training_session as _build_session,
)
from domain.models import ParticipantCompletion, Person
from infrastructure.storage.local_storage import LocalStorageAdapter
from use_cases.generate_certificates import GenerateCertificatesUseCase

COMMAND_PATH = (
    Path(__file__).resolve().parents[2]
    / "infrastructure"
    / "certificates"
    / "management"
    / "commands"
    / "generate_test_certificate.py"
)


def _load_command_module():
    spec = importlib.util.spec_from_file_location("generate_test_certificate", COMMAND_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


_CMD = _load_command_module()
DEFAULT_STUDENTS = _CMD.DEFAULT_STUDENTS
_build_artifact_namer = _CMD._build_artifact_namer
_parse_students = _CMD._parse_students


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


def test_use_case_multiple_participants_distinct_artifacts(tmp_path: Path):
    session = _build_session(tenant_id="tenant_multi")
    session.participants = [
        ParticipantCompletion(
            id=uuid4(),
            student=Person(name=name, document=doc),
            completion_date=session.course.end_date,
            attendance_checked=True,
            efficacy_approved=True,
            rescheduled=False,
        )
        for name, doc in DEFAULT_STUDENTS[:3]
    ]
    repo = FakeSessionRepositoryWithPersistence(
        sessions={(session.tenant_id, session.id): session}
    )
    adapter = LocalStorageAdapter(base_dir=tmp_path, base_url="/media/artifacts")

    namer = _build_artifact_namer("tenant_multi", "Cliente Teste")
    seq_counter = {"cert": 0}

    def named_uploader(path: str, content: bytes, content_type: str) -> str:
        return adapter.upload_bytes(path, content, content_type)

    def artifact_namer(kind, s, p, seq=0):
        if kind == "attendance_list":
            return namer(kind, s, p, seq)
        seq_counter["cert"] += 1
        return namer(kind, s, p, seq or seq_counter["cert"])

    use_case = GenerateCertificatesUseCase(
        session_repository=repo,
        render_attendance_list=lambda _s: b"%PDF-lista",
        render_certificate=lambda _s, p: f"%PDF-{p.student.name}".encode(),
        storage_uploader=named_uploader,
        artifact_namer=artifact_namer,
    )

    result = use_case.execute(session_id=session.id, tenant_id=session.tenant_id)

    cert_urls = [url for key, url in result.uploaded_urls.items() if key is not None]
    assert len(cert_urls) == 3
    assert len(set(cert_urls)) == 3


def test_parse_students_custom_and_fallback():
    assert _parse_students(None) == DEFAULT_STUDENTS
    assert _parse_students("Ana:111; Bruno : 222 ; ") == [
        ("Ana", "111"),
        ("Bruno", "222"),
    ]