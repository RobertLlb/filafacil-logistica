"""Casos de aceitação do módulo acadêmico de manifestos."""
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import pytest

from filafacil.manifestos.validador import carregar_manifesto, validar_manifesto
from filafacil.manifestos.artefato import gerar_artefato

RAIZ = Path(__file__).resolve().parents[1]
EXEMPLOS = RAIZ / "docs" / "05-devops"


def test_json_aprovado():
    assert validar_manifesto(carregar_manifesto(EXEMPLOS / "manifesto-aprovado.json")) == {
        "total_registros": 2, "total_erros": 0, "erros": [], "status": "aprovado"
    }


def test_csv_reprovado():
    resultado = validar_manifesto(carregar_manifesto(EXEMPLOS / "manifesto-reprovado.csv"))
    assert resultado["status"] == "reprovado"
    assert resultado["total_registros"] == 3
    assert resultado["total_erros"] == 5
    assert {item["codigo"] for item in resultado["erros"]} == {
        "rota_vazia", "responsavel_ausente", "veiculo_ausente", "campo_obrigatorio", "pacote_duplicado"
    }


def test_manifesto_vazio():
    assert validar_manifesto([])["erros"][0]["codigo"] == "manifesto_vazio"


def test_tipos_invalidos_e_duplicata_normalizada():
    dados = [{"pacote": " X ", "rota": "r", "veiculo": "v", "responsavel": "A", "status": "s"},
             {"pacote": "x", "rota": " ", "veiculo": 1, "responsavel": None, "status": "s"},
             "registro inválido"]
    resultado = validar_manifesto(dados)
    assert resultado["total_erros"] == 5


@pytest.mark.parametrize("nome,conteudo", [
    ("m.json", '{"pacote":"X"}'), ("m.json", "{"), ("m.csv", "pacote,rota\nX,R"),
    ("m.csv", "pacote,rota,veiculo,responsavel,status,pacote\nX,R,V,A,S,X"),
    ("m.txt", "texto")
])
def test_arquivo_invalido(tmp_path, nome, conteudo):
    caminho = tmp_path / nome
    caminho.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ValueError):
        carregar_manifesto(caminho)


@pytest.mark.parametrize("nome,retorno", [("manifesto-aprovado.json", 0), ("manifesto-reprovado.csv", 1)])
def test_cli(tmp_path, nome, retorno):
    relatorio = tmp_path / "relatorio.json"
    proc = subprocess.run([sys.executable, "-m", "filafacil.manifestos", str(EXEMPLOS / nome),
                           "--relatorio", str(relatorio)], cwd=RAIZ, capture_output=True, text=True,
                          encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    assert proc.returncode == retorno
    assert json.loads(proc.stdout) == json.loads(relatorio.read_text(encoding="utf-8"))


def test_artefato_reproduzivel_e_sem_dados_privados(tmp_path):
    a = gerar_artefato(tmp_path / "a.zip")
    b = gerar_artefato(tmp_path / "b.zip")
    assert a.read_bytes() == b.read_bytes()
    with ZipFile(a) as pacote:
        nomes = pacote.namelist()
        assert nomes
        assert all(not n.endswith((".pdf", ".db", ".env")) for n in nomes)
        assert "filafacil/manifestos/__main__.py" in nomes
