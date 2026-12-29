"""Regras acadêmicas para os módulos de software básico/intermediário."""
import asyncio
from dataclasses import dataclass, field
from functools import reduce
from copy import deepcopy

from .repository import ErroArquivo
from .integracao import ErroAPI

PRIORIDADES = ("baixa", "media", "alta")
STATUS = ("pendente", "em_rota", "concluida")


@dataclass
class Estado:
    """Fonte central de estado de interface; não depende do armazenamento."""
    coletas: list = field(default_factory=list)
    carregando: bool = False
    ultimo_erro: str | None = None
    tipo_erro: str | None = None
    filtros: dict = field(default_factory=dict)


def validar_cadastro(nome, endereco, pacotes, prioridade):
    nome, endereco = nome.strip(), endereco.strip()
    prioridade = prioridade.strip().lower()
    if not nome or not endereco:
        raise ValueError("Nome e endereço são obrigatórios.")
    if type(pacotes) is not int or pacotes <= 0:
        raise ValueError("A quantidade de pacotes deve ser um inteiro positivo.")
    if prioridade not in PRIORIDADES:
        raise ValueError("Prioridade deve ser baixa, media ou alta.")
    return nome, endereco, pacotes, prioridade


def filtrar(coletas, status=None, prioridade=None, nome=None):
    if status is not None and status not in STATUS:
        raise ValueError("Status inválido.")
    if prioridade is not None and prioridade not in PRIORIDADES:
        raise ValueError("Prioridade inválida.")
    # filter aplica simultaneamente os critérios selecionados.
    return list(filter(lambda c: (status is None or c["status"] == status)
                       and (prioridade is None or c["prioridade"] == prioridade)
                       and (nome is None or nome.casefold() in c["nome_cliente"].casefold()), coletas))


def resumir(coletas):
    # map extrai os valores e reduce soma sem alterar as coletas originais.
    total_pacotes = reduce(lambda total, n: total + n,
                           map(lambda c: c["quantidade_pacotes"], coletas), 0)
    return {"total_coletas": len(coletas), "total_pacotes": total_pacotes,
            "por_status": {s: len(filtrar(coletas, status=s)) for s in STATUS},
            "por_prioridade": {p: len(filtrar(coletas, prioridade=p)) for p in PRIORIDADES}}


class ServicoColetas:
    def __init__(self, repositorio, cep=None, *, intermediario=False):
        self.repositorio = repositorio
        self.cep = cep
        self.intermediario = intermediario
        self.estado = Estado()
        self._lock = asyncio.Lock()

    async def _executar(self, operacao):
        # Serializa operações concorrentes sobre o mesmo arquivo e estado.
        async with self._lock:
            self.estado.carregando = True
            self.estado.ultimo_erro = self.estado.tipo_erro = None
            try:
                return await operacao()
            except (ValueError, ErroArquivo, ErroAPI) as erro:
                self.estado.ultimo_erro = str(erro)
                self.estado.tipo_erro = ("arquivo" if isinstance(erro, ErroArquivo)
                                         else "api" if isinstance(erro, ErroAPI) else "entrada")
                raise
            finally:
                self.estado.carregando = False

    async def iniciar(self):
        async def operacao():
            self.estado.coletas = (await self.repositorio.carregar_async() if self.intermediario
                                   else self.repositorio.carregar())
            return self.listar()
        return await self._executar(operacao)

    async def _persistir(self, coletas):
        # A memória só muda quando a gravação é bem-sucedida.
        if self.intermediario:
            await self.repositorio.salvar_async(coletas)
        else:
            self.repositorio.salvar(coletas)
        self.estado.coletas = coletas

    async def cadastrar(self, nome, endereco, pacotes, prioridade, *, cep=None):
        async def operacao():
            nome_ok, endereco_ok, pacotes_ok, prioridade_ok = validar_cadastro(nome, endereco, pacotes, prioridade)
            coleta = {"id": max((c["id"] for c in self.estado.coletas), default=0)+1,
                      "nome_cliente": nome_ok, "endereco": endereco_ok,
                      "quantidade_pacotes": pacotes_ok, "prioridade": prioridade_ok, "status": "pendente"}
            if self.intermediario:
                if not cep or self.cep is None:
                    raise ValueError("CEP é obrigatório no modo intermediário.")
                dados = await self.cep.consultar(cep)
                coleta["dados_cep"] = dados
            await self._persistir([*self.estado.coletas, coleta])
            return deepcopy(coleta)
        return await self._executar(operacao)

    def listar(self, **filtros):
        try:
            linhas = filtrar(self.estado.coletas, **filtros)
        except ValueError as erro:
            self.estado.ultimo_erro, self.estado.tipo_erro = str(erro), "entrada"
            raise
        self.estado.ultimo_erro = self.estado.tipo_erro = None
        self.estado.filtros = dict(filtros)
        return deepcopy(sorted(linhas, key=lambda c: c["id"]))

    async def atualizar(self, identificador, status):
        async def operacao():
            if status not in STATUS:
                raise ValueError("Status inválido.")
            coletas = deepcopy(self.estado.coletas)
            for coleta in coletas:
                if coleta["id"] == identificador:
                    coleta["status"] = status
                    await self._persistir(coletas)
                    return deepcopy(coleta)
            raise ValueError("Coleta não encontrada.")
        return await self._executar(operacao)

    async def remover(self, identificador):
        async def operacao():
            coletas = [c for c in self.estado.coletas if c["id"] != identificador]
            if len(coletas) == len(self.estado.coletas):
                raise ValueError("Coleta não encontrada.")
            await self._persistir(coletas)
        await self._executar(operacao)

    def resumo(self):
        return resumir(self.estado.coletas)
