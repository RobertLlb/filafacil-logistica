from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from assistente import perguntar_ia
from rag import responder_com_documentos
from agente import conversar_com_agente

import integracao
import service

app = FastAPI(title="FilaFácil Logística API")


class ColetaEntrada(BaseModel):
    nome_cliente: str
    cep: str
    numero: str
    quantidade_pacotes: int
    prioridade: str


class StatusEntrada(BaseModel):
    status: str

class PerguntaEntrada(BaseModel):
    pergunta: str


def coleta_para_dict(coleta):
    return {
        "id": coleta.id,
        "nome_cliente": coleta.nome_cliente,
        "endereco": coleta.endereco,
        "quantidade_pacotes": coleta.quantidade_pacotes,
        "prioridade": coleta.prioridade,
        "status": coleta.status,
        "criado_em": coleta.criado_em.isoformat(),
    }


@app.get("/coletas")
def listar_coletas(status: str | None = None, prioridade: str | None = None):
    try:
        if status:
            coletas = service.filtrar_por_status(status)
        elif prioridade:
            coletas = service.filtrar_por_prioridade(prioridade)
        else:
            coletas = service.listar_coletas()
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))
    return [coleta_para_dict(coleta) for coleta in coletas]


@app.post("/coletas", status_code=201)
def cadastrar_coleta(dados: ColetaEntrada):
    try:
        endereco_base = integracao.buscar_endereco_por_cep(dados.cep)
        endereco = f"{endereco_base}, {dados.numero}"
        coleta = service.cadastrar_coleta(
            dados.nome_cliente, endereco, dados.quantidade_pacotes, dados.prioridade
        )
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))
    return coleta_para_dict(coleta)


@app.patch("/coletas/{coleta_id}/status")
def atualizar_status(coleta_id: int, dados: StatusEntrada):
    try:
        coleta = service.mudar_status(coleta_id, dados.status)
    except ValueError as erro:
        raise HTTPException(status_code=404, detail=str(erro))
    return coleta_para_dict(coleta)


@app.delete("/coletas/{coleta_id}")
def deletar_coleta(coleta_id: int):
    try:
        service.remover_coleta(coleta_id)
    except ValueError as erro:
        raise HTTPException(status_code=404, detail=str(erro))
    return {"mensagem": f"Coleta #{coleta_id} deletada."}


@app.get("/resumo")
def resumo():
    return service.resumo_operacional()



@app.post("/assistente")
def assistente(dados: PerguntaEntrada):
    coletas = service.listar_coletas()
    contexto = "\n".join(str(coleta) for coleta in coletas)
    resposta = perguntar_ia(dados.pergunta, contexto)
    return {"pergunta": dados.pergunta, "resposta": resposta}






@app.post("/assistente/documentos")
def assistente_documentos(dados: PerguntaEntrada):

    resultado = responder_com_documentos(dados.pergunta)

    return {"pergunta": dados.pergunta, **resultado}




@app.post("/agente")
def agente(dados: PerguntaEntrada):
    resposta = conversar_com_agente(dados.pergunta)
    return {"pergunta": dados.pergunta, "resposta": resposta}