"""Persistência relacional: mantém SQLAlchemy e as consultas isoladas da interface."""

from filafacil.persistence.models import Coleta, Session


def inserir(nome_cliente, endereco, quantidade_pacotes, prioridade):
    """Persiste a coleta e recupera seus campos gerados pelo banco."""
    with Session() as sessao:
        coleta = Coleta(nome_cliente=nome_cliente, endereco=endereco,
                        quantidade_pacotes=quantidade_pacotes, prioridade=prioridade)
        sessao.add(coleta)
        sessao.commit()
        sessao.refresh(coleta)
        return coleta


def listar_filtradas(status=None, prioridade=None, nome=None):
    """Combina os filtros como WHERE/AND via ORM, sem montar SQL manual."""
    with Session() as sessao:
        consulta = sessao.query(Coleta)
        if status is not None:
            consulta = consulta.filter(Coleta.status == status)
        if prioridade is not None:
            consulta = consulta.filter(Coleta.prioridade == prioridade)
        if nome is not None:
            # autoescape impede que % e _ digitados pelo usuário alterem a busca.
            consulta = consulta.filter(Coleta.nome_cliente.icontains(nome, autoescape=True))
        return consulta.order_by(Coleta.id).all()


def listar_todas():
    """Lista em ordem estável por identificador."""
    return listar_filtradas()


def buscar_por_status(status):
    return listar_filtradas(status=status)


def buscar_por_prioridade(prioridade):
    return listar_filtradas(prioridade=prioridade)


def buscar_por_cliente(nome):
    return listar_filtradas(nome=nome)


def atualizar_status(coleta_id, novo_status):
    """A atualização só acontece se a coleta existir."""
    with Session() as sessao:
        coleta = sessao.get(Coleta, coleta_id)
        if coleta is None:
            return None
        coleta.status = novo_status
        sessao.commit()
        sessao.refresh(coleta)
        return coleta


def deletar(coleta_id):
    """Confirma a existência antes de remover; retorna sucesso ou falha."""
    with Session() as sessao:
        coleta = sessao.get(Coleta, coleta_id)
        if coleta is None:
            return False
        sessao.delete(coleta)
        sessao.commit()
        return True
