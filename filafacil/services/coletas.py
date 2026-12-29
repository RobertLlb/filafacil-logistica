"""Regras de negócio da coleta. Nenhuma consulta SQL ou leitura do terminal aqui."""
from collections import Counter
from functools import reduce
from filafacil.persistence import repository

PRIORIDADES = ("baixa", "media", "alta")
STATUS = ("pendente", "em_coleta", "coletada", "cancelada")


class ColetaNaoEncontrada(ValueError):
    """Erro específico para distinguir registro ausente de valor inválido."""


def _texto(valor, campo, limite):
    # Validação central: impede valor vazio, tipo incorreto e texto além da coluna.
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} é obrigatório.")
    valor = valor.strip()
    if len(valor) > limite:
        raise ValueError(f"{campo} deve ter no máximo {limite} caracteres.")
    return valor


def _identificador(valor):
    if type(valor) is not int or valor <= 0:
        raise ValueError("Identificador deve ser um inteiro positivo.")
    return valor


def _prioridade(prioridade):
    if prioridade not in PRIORIDADES:
        raise ValueError(f"Prioridade inválida. Use: {', '.join(PRIORIDADES)}")
    return prioridade


def _status(status):
    # Mantém os status já armazenados. Não converte registros antigos.
    if status not in STATUS:
        raise ValueError(f"Status inválido. Use: {', '.join(STATUS)}")
    return status


def cadastrar_coleta(nome_cliente, endereco, quantidade_pacotes, prioridade):
    nome_cliente = _texto(nome_cliente, "Nome do cliente", 120)
    endereco = _texto(endereco, "Endereço", 255)
    if type(quantidade_pacotes) is not int or quantidade_pacotes <= 0:
        raise ValueError("Quantidade de pacotes deve ser um inteiro maior que zero.")
    return repository.inserir(nome_cliente, endereco, quantidade_pacotes, _prioridade(prioridade))


def listar_coletas():
    return repository.listar_todas()


def filtrar_por_status(status):
    return repository.buscar_por_status(_status(status))


def filtrar_por_prioridade(prioridade):
    return repository.buscar_por_prioridade(_prioridade(prioridade))


def filtrar_por_cliente(nome):
    return repository.buscar_por_cliente(_texto(nome, "Nome do cliente", 120))


def filtrar_coletas(status=None, prioridade=None, cliente=None):
    """Valida os filtros antes de combiná-los no repository."""
    if status is None and prioridade is None and cliente is None:
        return listar_coletas()
    return repository.listar_filtradas(
        _status(status) if status is not None else None,
        _prioridade(prioridade) if prioridade is not None else None,
        _texto(cliente, "Nome do cliente", 120) if cliente is not None else None,
    )


def mudar_status(coleta_id, novo_status):
    coleta = repository.atualizar_status(_identificador(coleta_id), _status(novo_status))
    if coleta is None:
        raise ColetaNaoEncontrada(f"Coleta #{coleta_id} não encontrada.")
    return coleta


def remover_coleta(coleta_id):
    if not repository.deletar(_identificador(coleta_id)):
        raise ColetaNaoEncontrada(f"Coleta #{coleta_id} não encontrada.")


def resumo_operacional():
    # map transforma registros em campos; reduce acumula a quantidade de pacotes.
    coletas = repository.listar_todas()
    pacotes = reduce(lambda soma, quantidade: soma + quantidade,
                     map(lambda coleta: coleta.quantidade_pacotes, coletas), 0)
    return {
        "total_coletas": len(coletas), "total_pacotes": pacotes,
        "por_status": dict(Counter(map(lambda c: c.status, coletas))),
        "por_prioridade": dict(Counter(map(lambda c: c.prioridade, coletas))),
    }
