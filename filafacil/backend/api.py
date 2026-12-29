"""API REST local, com versões de janelas coexistindo sobre o mesmo repositório."""
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from time import perf_counter
import logging
import os

from fastapi import FastAPI, HTTPException, Depends, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy import create_engine, select, text, func
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from .models import Base, Doca, Janela
from .contracts import DocaEntrada, DocaAtualizacao, DocaStatus, JanelaEntrada, AnexoEntrada
from .storage import StorageLocal

LOG = logging.getLogger("uvicorn.error.filafacil.backend")
RAIZ = Path(__file__).resolve().parents[2]

def create_app(db_url=None, storage=None, ambiente=None, versao="1.0.0"):
    """Fábrica: o banco existente nunca é aberto por padrão."""
    db_url = db_url or os.getenv("FILAFACIL_BACKEND_DATABASE_URL") or URL.create(
        "sqlite", database=str(RAIZ / "filafacil-backend.db"))
    ambiente = ambiente or os.getenv("FILAFACIL_BACKEND_AMBIENTE", "local")
    storage = storage or StorageLocal(os.getenv("FILAFACIL_BACKEND_STORAGE", str(RAIZ / "anexos-backend")))
    url = make_url(db_url)
    if url.get_backend_name() == "sqlite" and url.database not in (None, "", ":memory:"):
        if Path(url.database).resolve() == (RAIZ / "filafacil.db").resolve():
            raise ValueError("Banco de coletas original não pode ser usado pelo backend.")
    opcoes = {}
    if url.get_backend_name() == "sqlite":
        opcoes["connect_args"] = {"check_same_thread": False}
        if url.database in (None, "", ":memory:"):
            opcoes["poolclass"] = StaticPool
    motor = create_engine(url, **opcoes)
    inicializacao = datetime.now(timezone.utc).isoformat()

    @asynccontextmanager
    async def lifespan(app):
        Base.metadata.create_all(motor)
        LOG.info("backend iniciado ambiente=%s versao=%s", ambiente, versao)
        yield
        motor.dispose()

    app = FastAPI(title="FilaFácil — Backend acadêmico", version=versao, lifespan=lifespan)

    @app.middleware("http")
    async def registrar(request: Request, call_next):
        inicio = perf_counter()
        resposta = await call_next(request)
        # Registra modelo de rota, nunca placa, nome, corpo, query ou credencial.
        rota = request.scope.get("route")
        LOG.info("metodo=%s rota=%s status=%s ambiente=%s versao=%s ms=%.1f",
                 request.method, getattr(rota, "path", "desconhecida"),
                 resposta.status_code, ambiente, versao, 1000*(perf_counter()-inicio))
        return resposta

    @app.exception_handler(RequestValidationError)
    async def erro_validacao(request, exc):
        # Não ecoar entrada rejeitada (placa ou conteúdo do anexo).
        detalhes=[{"campo":".".join(map(str,e["loc"])),"tipo":e["type"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail":detalhes})

    @app.exception_handler(SQLAlchemyError)
    async def erro_db(request, exc):
        LOG.error("falha de banco ambiente=%s tipo=%s", ambiente, type(exc).__name__)
        return JSONResponse(status_code=503, content={"detail":"Banco temporariamente indisponível."})

    def sessao():
        with Session(motor) as s:
            yield s

    def obter(s, modelo, id):
        item = s.get(modelo, id)
        if item is None:
            raise HTTPException(404, "Registro não encontrado.")
        return item

    def lock_escrita(s):
        # SQLite serializa o teste de conflito com a escrita. Para outro dialeto,
        # bloqueio transacional equivalente deve ser configurado antes de produção.
        if motor.dialect.name == "sqlite":
            s.execute(text("BEGIN IMMEDIATE"))
        elif motor.dialect.name == "postgresql":
            s.execute(text("LOCK TABLE agendamentos_docas IN SHARE ROW EXCLUSIVE MODE"))

    def conflito(s, dados, id=None):
        q = select(Doca.id).where(Doca.data == dados.data, Doca.doca == dados.doca,
             Doca.status.in_(["agendado","em_descarga"]), Doca.inicio < dados.fim, Doca.fim > dados.inicio)
        if id is not None:
            q = q.where(Doca.id != id)
        if s.scalar(q.limit(1)) is not None:
            raise HTTPException(409,"Doca ocupada no intervalo informado.")

    def doca_saida(d):
        return {k:getattr(d,k) for k in ("id","transportadora","placa","doca","data","inicio","fim","status","anexo_ref")}

    def janela_saida(j, v2=False):
        status = "cancelada" if j.cancelada else ("lotada" if j.capacidade_ocupada == j.capacidade_maxima else "disponivel")
        resultado={k:getattr(j,k) for k in ("id","data","inicio","fim","capacidade_maxima","capacidade_ocupada")}
        resultado["status"]=status
        if v2:
            resultado["vagas_disponiveis"]=0 if j.cancelada else j.capacidade_maxima-j.capacidade_ocupada
        return resultado

    @app.get("/health")
    def health(s=Depends(sessao)):
        try:
            quantidade=s.scalar(select(func.count(Janela.id)))
            return {"status":"ok","banco":"ok","ambiente":ambiente,"versao":versao,
                    "janelas":quantidade,"inicializacao":inicializacao}
        except SQLAlchemyError:
            LOG.error("health banco indisponível ambiente=%s", ambiente)
            return JSONResponse(status_code=503, content={"status":"erro","banco":"indisponivel","ambiente":ambiente,"versao":versao})

    @app.post("/agendamentos", status_code=201)
    def criar_doca(dados:DocaEntrada,s=Depends(sessao)):
        lock_escrita(s)
        conflito(s,dados)
        d=Doca(**dados.model_dump())
        s.add(d); s.commit(); s.refresh(d)
        return doca_saida(d)

    @app.get("/agendamentos")
    def listar_docas(data:date|None=None,s=Depends(sessao)):
        q=select(Doca).order_by(Doca.data,Doca.inicio,Doca.id)
        if data is not None: q=q.where(Doca.data==data)
        return [doca_saida(d) for d in s.scalars(q)]

    @app.get("/agendamentos/{id}")
    def consultar_doca(id:int,s=Depends(sessao)):
        return doca_saida(obter(s,Doca,id))

    @app.put("/agendamentos/{id}")
    def atualizar_doca(id:int,dados:DocaAtualizacao,s=Depends(sessao)):
        lock_escrita(s)
        d=obter(s,Doca,id)
        if dados.status in ("agendado","em_descarga"): conflito(s,dados,id)
        for k,v in dados.model_dump().items(): setattr(d,k,v)
        s.commit();s.refresh(d)
        return doca_saida(d)

    @app.patch("/agendamentos/{id}/status")
    def status_doca(id:int,dados:DocaStatus,s=Depends(sessao)):
        lock_escrita(s)
        d=obter(s,Doca,id)
        if dados.status in ("agendado","em_descarga"): conflito(s,d,id)
        d.status=dados.status;s.commit();s.refresh(d)
        return doca_saida(d)

    @app.delete("/agendamentos/{id}")
    def cancelar_doca(id:int,s=Depends(sessao)):
        # Exclusão lógica preserva rastreabilidade.
        return status_doca(id,DocaStatus(status="cancelado"),s)

    @app.post("/agendamentos/{id}/anexo",status_code=201)
    def anexar(id:int,dados:AnexoEntrada,s=Depends(sessao)):
        d=obter(s,Doca,id)
        anterior=d.anexo_ref
        try: referencia=storage.guardar(dados.nome,dados.conteudo_base64)
        except ValueError as e: raise HTTPException(422,str(e)) from None
        except OSError: raise HTTPException(503,"Storage indisponível.") from None
        d.anexo_ref=referencia
        try: s.commit()
        except SQLAlchemyError:
            storage.remover(referencia)
            raise
        if anterior: storage.remover(anterior)
        return {"referencia":referencia}

    def salvar_janela(s,dados,j=None):
        if j is None:
            j=Janela(**dados.model_dump());s.add(j)
        else:
            for k,v in dados.model_dump().items(): setattr(j,k,v)
        try:s.commit()
        except IntegrityError:
            s.rollback();raise HTTPException(409,"Já existe janela neste horário.") from None
        s.refresh(j)
        return j

    # Os handlers são registrados duas vezes, mas compartilham serviço, banco e schema.
    def registrar_janelas(prefixo,v2):
        @app.post(prefixo,status_code=201)
        def criar(dados:JanelaEntrada,s=Depends(sessao)):
            return janela_saida(salvar_janela(s,dados),v2)
        @app.get(prefixo)
        def listar(data:date|None=None,s=Depends(sessao)):
            q=select(Janela).order_by(Janela.data,Janela.inicio,Janela.id)
            if data is not None:q=q.where(Janela.data==data)
            return [janela_saida(j,v2) for j in s.scalars(q)]
        @app.get(prefixo+"/{id}")
        def consultar(id:int,s=Depends(sessao)):
            return janela_saida(obter(s,Janela,id),v2)
        @app.put(prefixo+"/{id}")
        def atualizar(id:int,dados:JanelaEntrada,s=Depends(sessao)):
            return janela_saida(salvar_janela(s,dados,obter(s,Janela,id)),v2)
        @app.delete(prefixo+"/{id}")
        def desativar(id:int,s=Depends(sessao)):
            j=obter(s,Janela,id);j.cancelada=1;s.commit();s.refresh(j)
            return janela_saida(j,v2)

    registrar_janelas("/api/v1/janelas",False)
    registrar_janelas("/api/v2/janelas",True)
    return app
