
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class Person:
    name: str
    document: str
    role: str = ""
    registry: str = ""
    signature_url: Optional[str] = None


@dataclass
class Course:
    name: str
    duration_hours: int
    start_date: date
    end_date: date
    legal_basis: str = ""
    schedule_time: str = ""
    location: str = ""
    program_content: str = ""


@dataclass
class CertificateTemplate:
    tenant_id: str
    code: str
    name: str
    id: UUID = field(default_factory=uuid4)
    template_file_path: Optional[str] = None
    template_blob_url: Optional[str] = None
    is_default: bool = False


@dataclass
class ParticipantCompletion:
    student: Person
    completion_date: date
    id: UUID = field(default_factory=uuid4)
    attendance_checked: bool = True
    efficacy_approved: bool = True
    rescheduled: bool = False
    certificate_pdf_url: Optional[str] = None
    generated_at: Optional[datetime] = None

    @property
    def is_eligible_for_certificate(self) -> bool:
        return (
            self.attendance_checked
            and self.efficacy_approved
            and not self.rescheduled
        )


@dataclass
class TrainingSession:
    tenant_id: str
    template_id: UUID
    course: Course
    instructor: Person
    technical_responsible: Person
    id: UUID = field(default_factory=uuid4)
    observations: str = ""
    attendance_list_pdf_url: Optional[str] = None
    participants: list[ParticipantCompletion] = field(default_factory=list)

    @property
    def eligible_participants(self) -> list[ParticipantCompletion]:
        return [p for p in self.participants if p.is_eligible_for_certificate]


@dataclass
class CourseCompletion:
    tenant_id: str
    student: Person
    instructor: Person
    course: Course