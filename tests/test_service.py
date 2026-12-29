from types import SimpleNamespace

import pytest

from filafacil.integrations import cep as integracao
from filafacil.persistence import repository
from filafacil.services import coletas as service


def test_cadastro_sem_nome_falha():
    with pytest.raises(ValueError):
        service.cadastrar_coleta("", "Rua A, 10", 3, "alta")


def test_cadastro_sem_endereco_falha():
    with pytest.raises(ValueError):
        service.cadastrar_coleta("Cliente", "", 3, "alta")


def test_cadastro_pacotes_zero_falha():
    with pytest.raises(ValueError):
        service.cadastrar_coleta("Cliente", "Rua A, 10", 0, "alta")


def test_cadastro_prioridade_invalida_falha():
    with pytest.raises(ValueError):
        service.cadastrar_coleta("Cliente", "Rua A, 10", 3, "urgente")


def test_filtro_status_invalido_falha():
    with pytest.raises(ValueError):
        service.filtrar_por_status("voando")


def test_cep_curto_falha():
    with pytest.raises(ValueError):
        integracao.buscar_endereco_por_cep("123")


def test_resumo_operacional(monkeypatch):
    coletas_falsas = [
        SimpleNamespace(status="pendente", prioridade="alta", quantidade_pacotes=5),
        SimpleNamespace(status="pendente", prioridade="baixa", quantidade_pacotes=2),
        SimpleNamespace(status="coletada", prioridade="alta", quantidade_pacotes=3),
    ]
    monkeypatch.setattr(repository, "listar_todas", lambda: coletas_falsas)

    resumo = service.resumo_operacional()

    assert resumo["total_coletas"] == 3
    assert resumo["total_pacotes"] == 10
    assert resumo["por_status"] == {"pendente": 2, "coletada": 1}
    assert resumo["por_prioridade"] == {"alta": 2, "baixa": 1}
