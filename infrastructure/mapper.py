from certificates.models import (
    CertificateTemplateModel,
    ParticipantCompletionModel,
    TrainingSessionModel,
)
from domain.models import (
    CertificateTemplate,
    Course,
    ParticipantCompletion,
    Person,
    TrainingSession,
)


class CertificateMapper:
    @staticmethod
    def template_to_domain(model: CertificateTemplateModel) -> CertificateTemplate:
        return CertificateTemplate(
            id=model.id,
            tenant_id=model.tenant_id,
            code=model.code,
            name=model.name,
            template_file_path=model.template_file.path if model.template_file else None,
            template_blob_url=model.template_blob_url,
            is_default=model.is_default,
        )

    @staticmethod
    def participant_to_domain(model: ParticipantCompletionModel) -> ParticipantCompletion:
        return ParticipantCompletion(
            id=model.id,
            student=Person(
                name=model.student_name,
                document=model.student_document,
                role=model.job_role,
                signature_url=model.student_signature_url,
            ),
            completion_date=model.completion_date,
            attendance_checked=model.attendance_checked,
            efficacy_approved=model.efficacy_approved,
            rescheduled=model.rescheduled,
            certificate_pdf_url=model.certificate_pdf_url,
            generated_at=model.generated_at,
        )

    @staticmethod
    def session_to_domain(model: TrainingSessionModel) -> TrainingSession:
        participants = [
            CertificateMapper.participant_to_domain(p)
            for p in model.participants.all()
        ]
        return TrainingSession(
            id=model.id,
            tenant_id=model.tenant_id,
            template_id=model.template_id,
            course=Course(
                name=model.course_name,
                duration_hours=model.duration_hours,
                start_date=model.start_date,
                end_date=model.end_date,
                legal_basis=model.legal_basis,
                schedule_time=model.schedule_time,
                location=model.location,
                program_content=model.program_content,
            ),
            instructor=Person(
                name=model.instructor_name,
                document="",
                role=model.instructor_role,
                registry=model.instructor_registry,
                signature_url=model.instructor_signature_url,
            ),
            technical_responsible=Person(
                name=model.technical_responsible_name,
                document="",
                registry=model.technical_responsible_registry,
                signature_url=model.technical_responsible_signature_url,
            ),
            observations=model.observations,
            attendance_list_pdf_url=model.attendance_list_pdf_url,
            participants=participants,
        )

    @staticmethod
    def session_to_defaults(
        session: TrainingSession,
        template_model: CertificateTemplateModel,
    ) -> dict:
        return {
            "tenant_id": session.tenant_id,
            "template": template_model,
            "course_name": session.course.name,
            "legal_basis": session.course.legal_basis,
            "duration_hours": session.course.duration_hours,
            "start_date": session.course.start_date,
            "end_date": session.course.end_date,
            "schedule_time": session.course.schedule_time,
            "location": session.course.location,
            "program_content": session.course.program_content,
            "instructor_name": session.instructor.name,
            "instructor_role": session.instructor.role,
            "instructor_registry": session.instructor.registry,
            "instructor_signature_url": session.instructor.signature_url,
            "technical_responsible_name": session.technical_responsible.name,
            "technical_responsible_registry": session.technical_responsible.registry,
            "technical_responsible_signature_url": session.technical_responsible.signature_url,
            "observations": session.observations,
            "attendance_list_pdf_url": session.attendance_list_pdf_url,
        }

    @staticmethod
    def participant_to_defaults(
        participant: ParticipantCompletion,
        session_model: TrainingSessionModel,
    ) -> dict:
        return {
            "training_session": session_model,
            "student_name": participant.student.name,
            "student_document": participant.student.document,
            "job_role": participant.student.role,
            "attendance_checked": participant.attendance_checked,
            "efficacy_approved": participant.efficacy_approved,
            "rescheduled": participant.rescheduled,
            "completion_date": participant.completion_date,
            "student_signature_url": participant.student.signature_url,
            "certificate_pdf_url": participant.certificate_pdf_url,
            "generated_at": participant.generated_at,
        }