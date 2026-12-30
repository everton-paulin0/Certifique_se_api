from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any, Dict, Union

from docxtpl import DocxTemplate


class DocxToPdfGenerator:
    def __init__(
        self,
        soffice_binary: str = "soffice",
        timeout_seconds: int = 30,
    ) -> None:
        self.soffice_binary = soffice_binary
        self.timeout_seconds = timeout_seconds

    def render_pdf(
        self,
        template_path: Union[str, Path],
        context: Dict[str, Any],
    ) -> bytes:
        template_file = Path(template_path)
        if not template_file.exists():
            raise FileNotFoundError(f"Template .docx não encontrado: {template_file}")

        soffice_path = shutil.which(self.soffice_binary) or self.soffice_binary

        with tempfile.TemporaryDirectory() as tmp_dir:
            work_dir = Path(tmp_dir)
            rendered_docx = work_dir / "documento.docx"
            expected_pdf = work_dir / "documento.pdf"

            tpl = DocxTemplate(str(template_file))
            tpl.render(context)
            tpl.save(str(rendered_docx))

            subprocess.run(
                [
                    soffice_path,
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(work_dir),
                    str(rendered_docx),
                ],
                check=True,
                timeout=self.timeout_seconds,
                capture_output=True,
            )

            if not expected_pdf.exists():
                raise RuntimeError("LibreOffice não gerou o PDF esperado.")

            return expected_pdf.read_bytes()