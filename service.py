import repository

PRIORIDADES = ["baixa", "media", "alta"]
STATUS = ["pendente", "em_coleta", "coletada", "cancelada"]


def cadastrar_coleta(nome_cliente, endereco, quantidade_pacotes, prioridade):
    if not nome_cliente.strip():
        raise ValueError("Nome do cliente é obrigatório.")
    if not endereco.strip():
        raise ValueError("Endereço é obrigatório.")
    if quantidade_pacotes <= 0:
        raise ValueError("Quantidade de pacotes deve ser maior que zero.")
    if prioridade not in PRIORIDADES:
        raise ValueError(f"Prioridade inválida. Use: {', '.join(PRIORIDADES)}")
    return repository.inserir(nome_cliente, endereco, quantidade_pacotes, prioridade)


def listar_coletas():
    return repository.listar_todas()


def filtrar_por_status(status):
    if status not in STATUS:
        raise ValueError(f"Status inválido. Use: {', '.join(STATUS)}")
    return repository.buscar_por_status(status)


def filtrar_por_prioridade(prioridade):
    if prioridade not in PRIORIDADES:
        raise ValueError(f"Prioridade inválida. Use: {', '.join(PRIORIDADES)}")
    return repository.buscar_por_prioridade(prioridade)


def filtrar_por_cliente(nome):
    if not nome.strip():
        raise ValueError("Informe parte do nome do cliente.")
    return repository.buscar_por_cliente(nome)


def mudar_status(coleta_id, novo_status):
    if novo_status not in STATUS:
        raise ValueError(f"Status inválido. Use: {', '.join(STATUS)}")
    coleta = repository.atualizar_status(coleta_id, novo_status)
    if coleta is None:
        raise ValueError(f"Coleta #{coleta_id} não encontrada.")
    return coleta


def remover_coleta(coleta_id):
    if not repository.deletar(coleta_id):
        raise ValueError(f"Coleta #{coleta_id} não encontrada.")

def resumo_operacional():
    coletas = repository.listar_todas()

    por_status = {}
    por_prioridade = {}
    total_pacotes = 0

    for coleta in coletas:
        por_status[coleta.status] = por_status.get(coleta.status, 0) + 1
        por_prioridade[coleta.prioridade] = por_prioridade.get(coleta.prioridade, 0) + 1
        total_pacotes += coleta.quantidade_pacotes

    return {
        "total_coletas": len(coletas),
        "total_pacotes": total_pacotes,
        "por_status": por_status,
        "por_prioridade": por_prioridade,
    }