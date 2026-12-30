from datetime import date
from typing import Dict, Optional
from uuid import UUID

from django.db import transaction
from django.utils.timezone import now


from certificates.models import (
    CertificateTemplateModel,
    ParticipantCompletionModel,
    TrainingSessionModel,
)
from domain.models import (
    CertificateTemplate,
    CourseCompletion,
    ParticipantCompletion,
    Person,
    TrainingSession,
)
from infrastructure.mapper import CertificateMapper


class DjangoTrainingSessionRepository:
    def __init__(self, mapper: Optional[CertificateMapper] = None):
        self.mapper = mapper or CertificateMapper()

    def get_template(
        self,
        tenant_id: str,
        code: str,
        template_id: Optional[UUID] = None,
    ) -> Optional[CertificateTemplate]:
        template_model = None

        if template_id is not None:
            template_model = CertificateTemplateModel.objects.filter(
                id=template_id,
                tenant_id=tenant_id,
            ).first()

        if template_model is None:
            template_model = CertificateTemplateModel.objects.filter(
                tenant_id=tenant_id,
                code=code,
            ).first()

        if template_model is None:
            template_model = CertificateTemplateModel.objects.filter(
                tenant_id=tenant_id,
                is_default=True,
            ).first()

        if template_model is None:
            return None

        return self.mapper.template_to_domain(template_model)

    def get_session_by_id(
        self,
        session_id: UUID,
        tenant_id: Optional[str] = None,
    ) -> Optional[TrainingSession]:
        queryset = TrainingSessionModel.objects.prefetch_related("participants")
        if tenant_id is not None:
            queryset = queryset.filter(tenant_id=tenant_id)

        session_model = queryset.filter(id=session_id).first()
        if session_model is None:
            return None

        return self.mapper.session_to_domain(session_model)

    def save_session(self, session: TrainingSession) -> TrainingSession:
        template_model = CertificateTemplateModel.objects.get(
            id=session.template_id,
            tenant_id=session.tenant_id,
        )

        session_model, _ = TrainingSessionModel.objects.update_or_create(
            id=session.id,
            defaults=self.mapper.session_to_defaults(session, template_model),
        )

        for participant in session.participants:
            ParticipantCompletionModel.objects.update_or_create(
                id=participant.id,
                defaults=self.mapper.participant_to_defaults(participant, session_model),
            )

        session.id = session_model.id
        return session

    def save_generated_artifacts_urls(
        self,
        session_id: UUID,
        tenant_id: str,
        attendance_list_pdf_url: Optional[str],
        certificate_pdf_urls: Dict[UUID, str],
    ) -> None:
        with transaction.atomic():
            updated = TrainingSessionModel.objects.filter(
                id=session_id,
                tenant_id=tenant_id,
            ).update(attendance_list_pdf_url=attendance_list_pdf_url)

            if updated == 0:
                raise ValueError(
                    f"Turma {session_id} não encontrada para o tenant '{tenant_id}'."
                )

            # for participant_id, url in certificate_pdf_urls.items():
            #     ParticipantCompletionModel.objects.filter(
            #         id=participant_id,
            #         training_session_id=session_id,
            #         training_session__tenant_id=tenant_id,
            #     ).update(
            #         certificate_pdf_url=url,
            #         generated_at=now,
            #     )
            generated_timestamp = now()

            for participant_id, url in certificate_pdf_urls.items():
                ParticipantCompletionModel.objects.filter(
                    id=participant_id,
                    training_session_id=session_id,
                    training_session__tenant_id=tenant_id,
                ).update(
                    certificate_pdf_url=url,
                    generated_at=generated_timestamp,
                )


class DjangoCourseCompletionRepository:
    """Adaptador de compatibilidade para o fluxo legado gravar como turma/participante."""

    def __init__(self, session_repository: Optional[DjangoTrainingSessionRepository] = None):
        self.session_repository = session_repository or DjangoTrainingSessionRepository()

    def save(self, completion: CourseCompletion) -> None:
        template = self.session_repository.get_template(
            tenant_id=completion.tenant_id,
            code="DEFAULT",
        )
        if template is None:
            template_model, _ = CertificateTemplateModel.objects.get_or_create(
                tenant_id=completion.tenant_id,
                code="DEFAULT",
                defaults={
                    "name": "Template Padrão",
                    "is_default": True,
                },
            )
            template_id = template_model.id
        else:
            template_id = template.id

        completion_date = completion.course.end_date or date.today()
        session = TrainingSession(
            tenant_id=completion.tenant_id,
            template_id=template_id,
            course=completion.course,
            instructor=completion.instructor,
            technical_responsible=completion.instructor,
            participants=[
                ParticipantCompletion(
                    student=Person(
                        name=completion.student.name,
                        document=completion.student.document,
                        signature_url=completion.student.signature_url,
                    ),
                    completion_date=completion_date,
                )
            ],
        )
        self.session_repository.save_session(session)


        