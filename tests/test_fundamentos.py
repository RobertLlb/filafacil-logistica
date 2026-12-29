import asyncio
import json
from pathlib import Path
import subprocess
import sys
import pytest

from filafacil.fundamentos.integracao import CepMock, ErroAPI
from filafacil.fundamentos.repository import RepositorioJSON, ErroArquivo
from filafacil.fundamentos.service import ServicoColetas


def test_crud_basico_e_reinicio(tmp_path):
    async def executar():
        repo = RepositorioJSON(tmp_path / "coletas.json")
        servico = ServicoColetas(repo)
        await servico.iniciar()
        a = await servico.cadastrar("Ana Fictícia", "Rua A", 3, "alta")
        b = await servico.cadastrar("Bruno Fictício", "Rua B", 2, "baixa")
        assert a["status"] == "pendente"
        assert servico.listar(prioridade="alta") == [a]
        assert servico.listar(nome="bruno") == [b]
        assert servico.estado.filtros == {"nome": "bruno"}
        await servico.atualizar(a["id"], "em_rota")
        assert servico.resumo()["total_pacotes"] == 5
        assert servico.resumo()["por_status"]["em_rota"] == 1
        novo = ServicoColetas(repo)
        await novo.iniciar()
        assert novo.listar(status="em_rota")[0]["id"] == a["id"]
        await novo.remover(b["id"])
        assert len(repo.carregar()) == 1
    asyncio.run(executar())


def test_async_cep_erro_e_estado(tmp_path):
    async def executar():
        repo = RepositorioJSON(tmp_path / "coletas.json")
        servico = ServicoColetas(repo, CepMock(), intermediario=True)
        await servico.iniciar()
        coleta = await servico.cadastrar("Ana", "Rua A", 3, "alta", cep="12345-678")
        assert coleta["dados_cep"]["cep"] == "12345678"
        with pytest.raises(ErroAPI):
            await servico.cadastrar("B", "Rua B", 2, "baixa", cep="00000000")
        assert not servico.estado.carregando
        assert servico.estado.tipo_erro == "api"
        assert len(servico.estado.coletas) == 1
        assert len(await repo.carregar_async()) == 1
        with pytest.raises(ValueError):
            await servico.cadastrar("", "A", 0, "alta", cep="12345678")
        assert servico.estado.tipo_erro == "entrada"
    asyncio.run(executar())


def test_json_corrupcao_preservada(tmp_path):
    arquivo = tmp_path / "coletas.json"
    arquivo.write_text("{", encoding="utf-8")
    async def executar():
        servico = ServicoColetas(RepositorioJSON(arquivo))
        with pytest.raises(ErroArquivo):
            await servico.iniciar()
        assert servico.estado.tipo_erro == "arquivo"
        assert arquivo.read_text(encoding="utf-8") == "{"
    asyncio.run(executar())


def test_falha_gravacao_nao_altera_memoria(tmp_path, monkeypatch):
    async def executar():
        repo = RepositorioJSON(tmp_path / "coletas.json")
        servico = ServicoColetas(repo)
        await servico.iniciar()
        await servico.cadastrar("A", "Rua A", 2, "alta")
        def falhar(_):
            raise ErroArquivo("Falha simulada")
        monkeypatch.setattr(repo, "salvar", falhar)
        with pytest.raises(ErroArquivo):
            await servico.atualizar(1, "em_rota")
        assert servico.estado.coletas[0]["status"] == "pendente"
        assert repo.carregar()[0]["status"] == "pendente"
    asyncio.run(executar())


@pytest.mark.parametrize("modo", ["basico", "intermediario"])
def test_entrada_terminal(tmp_path, modo):
    arquivo = tmp_path / "exemplo.json"
    entrada = "1\nAna Fictícia\nRua X\n3\nalta\n"
    if modo == "intermediario":
        entrada += "12345678\n"
    entrada += "6\n9\n"
    resultado = subprocess.run(
        [sys.executable, "-B", "-m", "filafacil.fundamentos", "--modo", modo,
         "--arquivo", str(arquivo)], input=entrada, encoding="utf-8",
        capture_output=True, timeout=12, cwd=Path(__file__).resolve().parents[1],
        env={**__import__("os").environ, "PYTHONIOENCODING":"utf-8"})
    assert resultado.returncode == 0, resultado.stderr
    assert "total_pacotes" in resultado.stdout
    assert json.loads(arquivo.read_text(encoding="utf-8"))[0]["nome_cliente"] == "Ana Fictícia"
