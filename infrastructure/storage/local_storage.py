from pathlib import Path
from typing import Union


class LocalStorageAdapter:
    def __init__(self, base_dir: Union[str, Path], base_url: str = "/media/artifacts") -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_url = base_url.rstrip("/")

    def upload_bytes(self, blob_path: str, content: bytes, content_type: str) -> str:
        relative_path = Path(blob_path.lstrip("/"))
        target_path = (self.base_dir / relative_path).resolve()

        if self.base_dir not in target_path.parents and target_path != self.base_dir:
            raise ValueError(f"Caminho inválido fora do diretório base: {blob_path}")

        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)

        return f"{self.base_url}/{relative_path.as_posix()}"