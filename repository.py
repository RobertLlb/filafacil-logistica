from models import Coleta, Session


def inserir(nome_cliente, endereco, quantidade_pacotes, prioridade):
    with Session() as sessao:
        coleta = Coleta(
            nome_cliente=nome_cliente,
            endereco=endereco,
            quantidade_pacotes=quantidade_pacotes,
            prioridade=prioridade,
        )
        sessao.add(coleta)
        sessao.commit()
        sessao.refresh(coleta)
        return coleta


def listar_todas():
    with Session() as sessao:
        return sessao.query(Coleta).order_by(Coleta.id).all()


def buscar_por_status(status):
    with Session() as sessao:
        return sessao.query(Coleta).filter(Coleta.status == status).all()


def buscar_por_prioridade(prioridade):
    with Session() as sessao:
        return sessao.query(Coleta).filter(Coleta.prioridade == prioridade).all()


def buscar_por_cliente(nome):
    with Session() as sessao:
        return (
            sessao.query(Coleta)
            .filter(Coleta.nome_cliente.ilike(f"%{nome}%"))
            .all()
        )


def atualizar_status(coleta_id, novo_status):
    with Session() as sessao:
        coleta = sessao.get(Coleta, coleta_id)
        if coleta is None:
            return None
        coleta.status = novo_status
        sessao.commit()
        sessao.refresh(coleta)
        return coleta


def deletar(coleta_id):
    with Session() as sessao:
        coleta = sessao.get(Coleta, coleta_id)
        if coleta is None:
            return False
        sessao.delete(coleta)
        sessao.commit()
        return True