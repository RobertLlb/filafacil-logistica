"""Teste o contrato de armazenamento e a aplicação PaaS sem conexão externa."""
from pathlib import Path
import hashlib
import json
import pytest
from fastapi.testclient import TestClient
from filafacil.cloud.storage import StorageLocal, StorageS3
from filafacil.cloud.relatorio import salvar_relatorio
from filafacil.cloud.app import app

def test_relatorio_e_storage_local(tmp_path):
    resultado = salvar_relatorio(StorageLocal(tmp_path))
    arquivo = tmp_path / resultado.chave
    assert arquivo.is_file()
    assert hashlib.sha256(arquivo.read_bytes()).hexdigest() == resultado.sha256
    relatorio = json.loads(arquivo.read_text(encoding="utf-8"))
    assert relatorio["status"] == "aprovado" and relatorio["total_registros"] == 2
    assert relatorio["origem"] == "dados_sinteticos"

@pytest.mark.parametrize("chave", ["../escape", "/absoluto", "a/../../b", "a\\b", "C:arquivo"])
def test_rejeita_chave_insegura(tmp_path, chave):
    with pytest.raises(ValueError):
        StorageLocal(tmp_path).salvar(chave, b"teste")

def test_contrato_s3_mock():
    class Mock:
        def put_object(self, **kwargs):
            self.enviado = kwargs
    cliente = Mock()
    resultado = salvar_relatorio(StorageS3(cliente, "bucket-ficticio"))
    assert cliente.enviado["Bucket"] == "bucket-ficticio"
    assert cliente.enviado["Metadata"]["sha256"] == resultado.sha256
    assert resultado.backend == "s3"

def test_app_demo():
    client = TestClient(app)
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/relatorio-exemplo").json()["origem"] == "dados_sinteticos"
    assert client.get("/coletas").status_code == 404
