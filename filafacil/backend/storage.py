"""Porta de storage substituível por object storage, sem credenciais no código."""
from pathlib import Path
from typing import Protocol
from uuid import uuid4
import base64

class Storage(Protocol):
    def guardar(self, nome: str, conteudo_base64: str) -> str: ...
    def remover(self, referencia: str) -> None: ...

class StorageLocal:
    LIMITE = 1024 * 1024
    def __init__(self, pasta):
        self.pasta = Path(pasta).resolve()

    def guardar(self, nome, conteudo_base64):
        # O nome fornecido nunca é usado como caminho. Apenas formatos acadêmicos.
        extensao = Path(nome).suffix.lower()
        if "/" in nome or "\\" in nome or extensao not in {".pdf", ".txt", ".jpg", ".jpeg", ".png"}:
            raise ValueError("Nome ou formato de anexo inválido.")
        try:
            dado = base64.b64decode(conteudo_base64, validate=True)
        except (ValueError, TypeError):
            raise ValueError("Conteúdo base64 inválido.") from None
        if not dado or len(dado) > self.LIMITE:
            raise ValueError("Anexo deve ter até 1 MiB.")
        self.pasta.mkdir(parents=True, exist_ok=True)
        referencia = uuid4().hex + extensao
        # Criação exclusiva impede sobrescrita, mesmo sob concorrência.
        with (self.pasta / referencia).open("xb") as arquivo:
            arquivo.write(dado)
        return referencia

    def remover(self, referencia):
        arquivo = (self.pasta / referencia).resolve()
        if arquivo.parent == self.pasta:
            arquivo.unlink(missing_ok=True)
