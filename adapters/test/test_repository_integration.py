from datetime import date
from uuid import uuid4
import pytest

from certificates.models import (
    CertificateTemplateModel,
    ParticipantCompletionModel,
    TrainingSessionModel,
)
from infrastructure.repositories import DjangoTrainingSessionRepository


def _seed_session(tenant_id: str = "tenant_a"):
    template = CertificateTemplateModel.objects.create(
        tenant_id=tenant_id,
        code="NR18",
        name="Template NR-18",
        is_default=True,
    )
    session = TrainingSessionModel.objects.create(
        id=uuid4(),
        tenant_id=tenant_id,
        template=template,
        course_name="NR-18",
        duration_hours=6,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        instructor_name="Carlos Mendes",
        technical_responsible_name="Carlos Mendes",
    )
    
    p_apto = ParticipantCompletionModel.objects.create(
        id=uuid4(),
        training_session=session,
        student_name="João Silva",
        student_document="123.456.789-00",
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=True,
        rescheduled=False,
    )
    p_outro = ParticipantCompletionModel.objects.create(
        id=uuid4(),
        training_session=session,
        student_name="Marcos Lima",
        student_document="234.567.890-11",
        completion_date=date(2026, 12, 2),
        attendance_checked=True,
        efficacy_approved=False,
        rescheduled=False,
    )
    return session, p_apto, p_outro


@pytest.mark.django_db
def test_save_generated_artifacts_urls_persists_for_tenant():
    repo = DjangoTrainingSessionRepository()
    session, p_apto, p_outro = _seed_session(tenant_id="tenant_a")

    attendance_url = f"/media/artifacts/tenant_a/sessions/{session.id}/lista_presenca.pdf"
    cert_url = (
        f"/media/artifacts/tenant_a/sessions/{session.id}/certificates/{p_apto.id}.pdf"
    )

    repo.save_generated_artifacts_urls(
        session_id=session.id,
        tenant_id="tenant_a",
        attendance_list_pdf_url=attendance_url,
        certificate_pdf_urls={p_apto.id: cert_url},
    )

    session.refresh_from_db()
    p_apto.refresh_from_db()
    p_outro.refresh_from_db()

    assert session.attendance_list_pdf_url == attendance_url
    assert p_apto.certificate_pdf_url == cert_url
    assert p_outro.certificate_pdf_url is None


@pytest.mark.django_db
def test_save_generated_artifacts_urls_blocks_cross_tenant():
    repo = DjangoTrainingSessionRepository()
    session, p_apto, _ = _seed_session(tenant_id="tenant_a")

    with pytest.raises(ValueError, match="tenant_b"):
        repo.save_generated_artifacts_urls(
            session_id=session.id,
            tenant_id="tenant_b",
            attendance_list_pdf_url="/media/artifacts/x/lista.pdf",
            certificate_pdf_urls={p_apto.id: "/media/artifacts/x/cert.pdf"},
        )

    session.refresh_from_db()
    p_apto.refresh_from_db()
    assert session.attendance_list_pdf_url is None
    assert p_apto.certificate_pdf_url is None


@pytest.mark.django_db
def test_save_generated_artifacts_urls_ignores_foreign_participant_id():
    repo = DjangoTrainingSessionRepository()
    session_a, _, _ = _seed_session(tenant_id="tenant_a")
    session_b, p_b, _ = _seed_session(tenant_id="tenant_b")

    repo.save_generated_artifacts_urls(
        session_id=session_a.id,
        tenant_id="tenant_a",
        attendance_list_pdf_url="/media/artifacts/tenant_a/lista.pdf",
        certificate_pdf_urls={p_b.id: "/media/artifacts/tenant_a/invasao.pdf"},
    )

    p_b.refresh_from_db()
    assert p_b.certificate_pdf_url is None