# Status do Projeto — certifique_se_api

**Última atualização:** Dezembro/2026  
**Progresso geral estimado:** ~70%

## Resumo por etapa
- [x] **Domínio e schema multitenant** (`domain/models.py`, `certificates/models.py`, migrações `0001_initial` e `0002_remove_coursecompletionmodel_course_and_more.py` aplicadas no PostgreSQL) — 100%
- [x] **Infraestrutura base e Admin** (`infrastructure/mapper.py`, `infrastructure/repositories.py`, `TabularInline`, `PROTECT` em template) — 90%
- [x] **Suíte de testes unitários inicial** (`pytest` + `pytest-django`, `pytest.ini`, `adapters/test/test_generate_certificates.py` com 2 testes passando) — 100% (núcleo atual)
- [~] **Caso de uso de emissão** (`use_cases/generate_certificates.py` — filtro NR-18 e isolamento por `tenant_id` prontos; falta expor/persistir `uploaded_urls`) — 65%
- [X] **Motor documental (`.docx` → PDF)** (alinhar `domain/interfaces.py`, remover/isolar dependência legada de `EnrollmentCertificateData` em `infrastructure/pdf/generator.py`, integrar `docxtpl` + LibreOffice) — 15%
- [ ] **Armazenamento em nuvem** (adaptador Azure Blob Storage + gravação de URLs de lista e certificados) — 0%
- [ ] **Testes de integração / E2E** (repositório real com PostgreSQL + fluxo multitenant ponta a ponta) — 0%

## Arquivos alterados / em atenção no Git
- `certificates/admin.py`, `certificates/models.py`
- `domain/models.py`
- `infrastructure/mapper.py`, `infrastructure/repositories.py`, `infrastructure/pdf/generator.py`
- `use_cases/generate_certificates.py`
- `adapters/test/test_generate_certificates.py`
- `pytest.ini`

## Próximos passos imediatos
1. Retornar `uploaded_urls` em `GenerateCertificatesResult` (e decidir onde persistir as URLs no repositório).
2. Alinhar `domain/interfaces.py` e o gerador em `infrastructure/pdf/generator.py`.
3. Implementar o uploader do Azure Blob Storage.
4. Adicionar teste de integração do `DjangoTrainingSessionRepository`.

## Como validar rápido
```powershell
python manage.py check
python manage.py showmigrations certificates
pytest -v