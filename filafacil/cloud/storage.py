"""Contrato de object storage e adaptadores local/S3, sem credenciais no código."""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import hashlib
import os
import tempfile


@dataclass(frozen=True)
class ObjetoSalvo:
    chave: str
    tamanho: int
    sha256: str
    backend: str


def _validar_chave(chave):
    """Uma chave de objeto não pode escapar da pasta autorizada."""
    if not chave or "\\" in chave or ":" in chave or chave.startswith("/"):
        raise ValueError("Chave inválida.")
    partes = chave.split("/")
    if any(x in ("", ".", "..") for x in partes):
        raise ValueError("Chave inválida.")
    return PurePosixPath(chave)


class StorageLocal:
    """Simula object storage com escrita atômica e hash verificável."""
    def __init__(self, diretorio):
        self.raiz = Path(diretorio).resolve()

    def salvar(self, chave, conteudo):
        chave = _validar_chave(chave)
        alvo = self.raiz.joinpath(*chave.parts).resolve()
        if not alvo.is_relative_to(self.raiz):
            raise ValueError("Objeto fora da raiz.")
        alvo.parent.mkdir(parents=True, exist_ok=True)
        temporario = None
        try:
            with tempfile.NamedTemporaryFile(dir=alvo.parent, delete=False) as arq:
                temporario = Path(arq.name)
                arq.write(conteudo)
            os.replace(temporario, alvo)
        finally:
            if temporario is not None and temporario.exists():
                temporario.unlink()
        return ObjetoSalvo(str(chave), len(conteudo), hashlib.sha256(conteudo).hexdigest(), "local")


class StorageS3:
    """Adapter para S3/R2. O cliente é recebido por injeção de dependência."""
    def __init__(self, cliente, bucket):
        if not bucket:
            raise ValueError("Defina FILAFACIL_BUCKET.")
        self.cliente, self.bucket = cliente, bucket

    def salvar(self, chave, conteudo):
        chave = str(_validar_chave(chave))
        digest = hashlib.sha256(conteudo).hexdigest()
        # Não envia objetos reais por padrão. Chamador explícito escolhe este adaptador.
        self.cliente.put_object(Bucket=self.bucket, Key=chave, Body=conteudo,
                                ContentType="application/json", Metadata={"sha256": digest})
        return ObjetoSalvo(chave, len(conteudo), digest, "s3")

    @classmethod
    def do_ambiente(cls):
        """Import opcional: boto3 só é necessário na etapa de cloud autorizada."""
        import boto3
        from botocore.config import Config
        endpoint = os.getenv("FILAFACIL_S3_ENDPOINT")
        if endpoint and not endpoint.startswith("https://"):
            raise ValueError("Endpoint cloud deve usar HTTPS.")
        cliente = boto3.client("s3", endpoint_url=endpoint,
            region_name=os.getenv("AWS_REGION", "auto"),
            config=Config(connect_timeout=5, read_timeout=10, retries={"max_attempts": 2}))
        return cls(cliente, os.getenv("FILAFACIL_BUCKET", ""))
