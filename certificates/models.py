import uuid
from django.db import models


class CertificateTemplateModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.CharField(max_length=100, db_index=True, verbose_name="Tenant / Cliente")
    code = models.CharField(max_length=50, verbose_name="Código do Tipo (ex: NR-18, NR-35)")
    name = models.CharField(max_length=150, verbose_name="Nome do Modelo")
    template_file = models.FileField(
        upload_to="certificate_templates/",
        blank=True,
        null=True,
        verbose_name="Arquivo Template (.docx)"
    )
    template_blob_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name="URL do Template no Azure Blob"
    )
    is_default = models.BooleanField(default=False, verbose_name="Padrão do Cliente?")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "certificate_templates"
        verbose_name = "Template de Certificado"
        verbose_name_plural = "Templates de Certificados"
        unique_together = ("tenant_id", "code")

    def __str__(self):
        return f"[{self.tenant_id}] {self.code} - {self.name}"


class TrainingSessionModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.CharField(max_length=100, db_index=True, verbose_name="Tenant / Cliente")
    template = models.ForeignKey(
        CertificateTemplateModel,
        on_delete=models.PROTECT,
        related_name="training_sessions",
        verbose_name="Template Visual"
    )

    course_name = models.CharField(max_length=255, verbose_name="Tipo / Nome do Treinamento")
    legal_basis = models.TextField(blank=True, verbose_name="Base Legal / Portaria")
    duration_hours = models.PositiveIntegerField(verbose_name="Carga Horária (horas)")
    start_date = models.DateField(verbose_name="Data de Início")
    end_date = models.DateField(verbose_name="Data de Término")
    schedule_time = models.CharField(max_length=100, blank=True, verbose_name="Horário de Realização")
    location = models.CharField(max_length=255, verbose_name="Local")

    program_content = models.TextField(verbose_name="Conteúdo Programático")

    instructor_name = models.CharField(max_length=255, verbose_name="Nome do Instrutor")
    instructor_role = models.CharField(max_length=150, blank=True, verbose_name="Cargo do Instrutor")
    instructor_registry = models.CharField(max_length=100, blank=True, verbose_name="Registro MTE / CREA Instrutor")
    instructor_signature_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="Assinatura Instrutor (URL)")

    technical_responsible_name = models.CharField(max_length=255, verbose_name="Responsável Técnico")
    technical_responsible_registry = models.CharField(max_length=100, blank=True, verbose_name="Registro Resp. Técnico")
    technical_responsible_signature_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="Assinatura Resp. Técnico (URL)")

    observations = models.TextField(blank=True, verbose_name="Observações da Lista de Presença")
    attendance_list_pdf_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="PDF Lista de Presença (URL)")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "training_sessions"
        verbose_name = "Turma / Treinamento"
        verbose_name_plural = "Turmas / Treinamentos"

    def __str__(self):
        return f"{self.course_name} - {self.end_date} ({self.tenant_id})"


class ParticipantCompletionModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    training_session = models.ForeignKey(
        TrainingSessionModel,
        on_delete=models.CASCADE,
        related_name="participants",
        verbose_name="Turma"
    )

    student_name = models.CharField(max_length=255, verbose_name="Nome do Participante")
    student_document = models.CharField(max_length=20, verbose_name="CPF / Documento")
    job_role = models.CharField(max_length=150, blank=True, verbose_name="Função / Cargo")
    attendance_checked = models.BooleanField(default=True, verbose_name="Visto (Sim/Não)")
    efficacy_approved = models.BooleanField(default=True, verbose_name="Eficácia (Sim/Não)")
    rescheduled = models.BooleanField(default=False, verbose_name="Reprogramado?")
    completion_date = models.DateField(verbose_name="Data de Conclusão")

    student_signature_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="Assinatura Participante (URL)")
    certificate_pdf_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="PDF Certificado (URL)")
    generated_at = models.DateTimeField(blank=True, null=True, verbose_name="Gerado em")

    class Meta:
        db_table = "participant_completions"
        verbose_name = "Participante / Certificado"
        verbose_name_plural = "Participantes / Certificados"

    def __str__(self):
        return f"{self.student_name} ({self.student_document})"