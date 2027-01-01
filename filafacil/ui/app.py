"""Fachada web local: integra serviços existentes sem duplicar regras de negócio."""
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
import csv
import json
import ipaddress
import logging
import os
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field, ConfigDict
from filafacil.config import PROJECT_ROOT
from filafacil.ui.geo import EntradaRota, Rotas
from filafacil.ui.pontos import CatalogoPontos, ConsultaCEP, EntradaPonto, StatusPonto, EntradaRotaPontos
from filafacil.backend.api import create_app as criar_backend
from filafacil.services import coletas as servico
from filafacil.manifestos.validador import carregar_manifesto, validar_manifesto
from filafacil.ai.inferencia import ServicoInferencia, Solicitacao
from filafacil.ai.prompts.fluxo import Atendimento, MotorPrompts

STATIC = Path(__file__).resolve().parent / "static"
DOCS = PROJECT_ROOT / "docs"
HOSTS = ["127.0.0.1", "localhost", "[::1]", "testserver"]


class EntradaColeta(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    nome_cliente: str = Field(min_length=1, max_length=120)
    endereco: str = Field(min_length=1, max_length=255)
    quantidade_pacotes: int = Field(gt=0)
    prioridade: Literal["baixa", "media", "alta"]


class ColetaComPontos(EntradaRotaPontos):
    nome_cliente: str = Field(min_length=1,max_length=120)
    quantidade_pacotes: int = Field(gt=0)
    prioridade: Literal["baixa","media","alta"]


class EntradaStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["pendente", "em_coleta", "coletada", "cancelada"]


class Manifesto(BaseModel):
    model_config = ConfigDict(extra="forbid")
    formato: Literal["json", "csv"]
    conteudo: str = Field(max_length=1024 * 1024)


class EntradaPrompt(BaseModel):
    tarefa: Literal["classificacao", "extracao", "sumarizacao", "resposta_interna", "transformacao"]
    historico: list[str] = Field(min_length=1, max_length=10)


def serializar(c):
    return {k:getattr(c,k) for k in ("id", "nome_cliente", "endereco",
                                    "quantidade_pacotes", "prioridade", "status", "criado_em")}


def _local(host):
    # TestClient usa host fictício; em execução real aceite somente loopback.
    if host in {"localhost", "testclient", "testserver"}:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _ler_json(caminho, padrao):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def create_app(db_url=None, storage=None, geo_db=None):
    """Um servidor local, com ciclo de vida do aplicativo de docas preservado."""
    backend = criar_backend(db_url=db_url, storage=storage)
    # Banco auxiliar separado; testes com banco operacional em memória não usam disco real.
    teste_memoria = db_url in ("sqlite://", "sqlite:///:memory:") or os.getenv("FILAFACIL_DATABASE_URL")=="sqlite:///:memory:"
    rotas = Rotas(geo_db if geo_db is not None else ":memory:" if teste_memoria else None)

    consulta_cep=ConsultaCEP()
    pontos=CatalogoPontos(rotas,consulta_cep)

    def obter_coleta(identificador):
        for coleta in servico.listar_coletas():
            if coleta.id == identificador:
                return coleta
        raise servico.ColetaNaoEncontrada(f"Coleta #{identificador} não encontrada.")

    @asynccontextmanager
    async def lifespan(app):
        # Starlette não executa automaticamente o lifespan de apps montados.
        try:
            async with backend.router.lifespan_context(backend):
                yield
        finally:
            rotas.fechar()

    app = FastAPI(title="FilaFácil - Central de Logística", lifespan=lifespan)

    @app.middleware("http")
    async def proteger_local(request: Request, call_next):
        if request.client and not _local(request.client.host):
            return JSONResponse({"detail":"Acesso restrito ao computador local."}, status_code=403)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origem = request.headers.get("origin")
            if origem:
                url = urlsplit(origem)
                if url.scheme != request.url.scheme or url.netloc != request.url.netloc:
                    return JSONResponse({"detail":"Origem externa não permitida."}, status_code=403)
            # Requisições de outras páginas não podem atuar por formulário cross-site.
            if request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail":"Origem externa não permitida."}, status_code=403)
        resposta = await call_next(request)
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        resposta.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith(("/ui/", "/backend/")):
            resposta.headers["Cache-Control"] = "no-store"
        return resposta

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS)

    @app.exception_handler(servico.ColetaNaoEncontrada)
    async def nao_encontrada(request, exc):
        return JSONResponse({"detail":str(exc)}, status_code=404)

    @app.exception_handler(ValueError)
    async def erro_valor(request, exc):
        return JSONResponse({"detail":str(exc)}, status_code=400)

    @app.get("/", include_in_schema=False)
    def inicio():
        return FileResponse(STATIC / "index.html")

    @app.get("/health")
    def health():
        return {"status":"ok","modo":"local","mode":"local",
                "gemini_inferencia":"desativada"}

    @app.get("/ui/coletas")
    def listar(status: str | None = None, prioridade: str | None = None, cliente: str | None = None):
        return [serializar(c) for c in servico.filtrar_coletas(status or None, prioridade or None, cliente or None)]

    @app.post("/ui/coletas", status_code=201)
    def criar(dados: EntradaColeta):
        return serializar(servico.cadastrar_coleta(**dados.model_dump()))

    @app.patch("/ui/coletas/{identificador}/status")
    def atualizar(identificador:int,dados:EntradaStatus):
        return serializar(servico.mudar_status(identificador,dados.status))

    @app.delete("/ui/coletas/{identificador}")
    def remover(identificador:int):
        coleta=obter_coleta(identificador)
        servico.remover_coleta(identificador)
        rotas.remover(coleta)
        return {"ok":True,"id":identificador}

    @app.get("/ui/pontos")
    def listar_pontos():
        return pontos.listar()

    @app.get("/ui/pontos/cep/{cep}")
    def buscar_cep(cep:str,request:Request):
        # A transmissão ocorre só neste endpoint; bloqueia acionar a consulta por página externa.
        origem=request.headers.get("origin")
        if request.headers.get("sec-fetch-site")=="cross-site" or (origem and origem!=str(request.base_url).rstrip("/")):
            raise HTTPException(403,"Origem externa não permitida.")
        return consulta_cep.consultar(cep)

    @app.post("/ui/pontos",status_code=201)
    def cadastrar_ponto(dados:EntradaPonto):
        return pontos.salvar(dados)

    @app.put("/ui/pontos/{id}")
    def editar_ponto(id:int,dados:EntradaPonto):
        return pontos.salvar(dados,id)

    @app.patch("/ui/pontos/{id}/status")
    def status_ponto(id:int,dados:StatusPonto):
        return pontos.alterar_status(id,dados.ativo)

    @app.put("/ui/coletas/{identificador}/rota-pontos")
    def rota_pontos(identificador:int,dados:EntradaRotaPontos):
        return pontos.rota(obter_coleta(identificador),dados)

    @app.post("/ui/coletas/com-pontos",status_code=201)
    def criar_com_pontos(dados:ColetaComPontos):
        # A mesma trava impede alterações nos pontos entre validação e snapshot.
        # Os bancos são distintos; se a segunda gravação falhar, compensamos só a nova coleta.
        with rotas.lock:
            o,d,entrada=pontos.preparar_rota(dados)
            if len(o["endereco"])>255:
                raise HTTPException(400,"Endereço da origem excede o limite da coleta.")
            c=servico.cadastrar_coleta(dados.nome_cliente,o["endereco"],dados.quantidade_pacotes,dados.prioridade)
            try:
                rota=rotas.salvar(c,entrada,origem_id=o["id"],destino_id=d["id"],origem_endereco=o["endereco"])
            except Exception as erro:
                log=logging.getLogger(__name__)
                log.error("Falha ao gravar rota da nova coleta ID %s (%s)",c.id,type(erro).__name__)
                try:
                    servico.remover_coleta(c.id)
                    rotas.remover(c)
                except Exception as erro_compensacao:
                    log.error("Falha na compensação da nova coleta ID %s (%s)",c.id,type(erro_compensacao).__name__)
                    raise HTTPException(500,"Falha de persistência e compensação; confira a nova coleta antes de repetir.") from None
                raise HTTPException(500,"Rota não gravada; a nova coleta foi revertida.") from None
            return {"coleta":serializar(c),"rota":rota}

    @app.get("/ui/mapa")
    def mapa():
        coletas=servico.listar_coletas()
        por_chave=rotas.listar(coletas)
        lista=[serializar(c) | {"rota":por_chave.get(rotas.chave(c))} for c in coletas]
        return {"coletas":lista,"sem_rota":sum(c["rota"] is None for c in lista),"total":len(lista)}

    @app.put("/ui/coletas/{identificador}/rota")
    def salvar_rota(identificador:int,dados:EntradaRota):
        return rotas.salvar(obter_coleta(identificador),dados)

    @app.delete("/ui/coletas/{identificador}/rota")
    def excluir_rota(identificador:int):
        rotas.remover(obter_coleta(identificador))
        return {"ok":True,"id":identificador}

    @app.get("/ui/resumo")
    def resumo():
        return servico.resumo_operacional()

    @app.post("/ui/manifestos")
    def manifesto(dados:Manifesto):
        # Não aceite caminho fornecido pelo usuário: use temporário descartável.
        if len(dados.conteudo.encode("utf-8")) > 1024*1024:
            raise HTTPException(413,"Manifesto excede 1 MiB.")
        with TemporaryDirectory() as pasta:
            arquivo=Path(pasta)/("manifesto."+dados.formato)
            arquivo.write_text(dados.conteudo,encoding="utf-8")
            try:
                return validar_manifesto(carregar_manifesto(arquivo))
            except (ValueError,csv.Error) as e:
                raise HTTPException(400,str(e)) from None

    @app.post("/ui/ia/triagem")
    def triagem(dados:Solicitacao):
        # Mock é sempre o padrão: nenhum cliente Gemini é inicializado aqui.
        with ServicoInferencia() as modelo:
            return modelo.inferir(dados).model_dump()

    @app.post("/ui/ia/prompts")
    def prompts(dados:EntradaPrompt):
        caso=Atendimento("INTERFACE-LOCAL")
        for texto in dados.historico:
            if not texto.strip() or len(texto)>4000:
                raise HTTPException(400,"Mensagem vazia ou superior a 4000 caracteres.")
            caso.receber(texto)
        return MotorPrompts().executar(dados.tarefa,caso)

    @app.get("/ui/evidencias")
    def evidencias():
        # Limita a leitura a dois arquivos de evidência; nunca lê .env ou credencial.
        progresso=_ler_json(DOCS/"progresso.json",{})
        gemini=_ler_json(DOCS/"06-modelos-inferencia"/"GEMINI-CONEXAO.json",{})
        return {k:progresso.get(k) for k in ("modulos","testes","atualizado")} | {
            "gemini":{k:gemini.get(k) for k in ("chave_configurada","autenticado","http","latencia_ms",
                  "modelos_retornados","inferencia_real_testada","nivel_cobranca_confirmado")}}

    app.mount("/backend",backend)
    app.mount("/static",StaticFiles(directory=STATIC,check_dir=False),name="static")
    app.mount("/docs-local",StaticFiles(directory=DOCS),name="docs-local")
    return app
