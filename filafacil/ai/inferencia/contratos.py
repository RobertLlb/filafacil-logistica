"""Contratos explícitos: nenhuma inferência inválida chega ao domínio."""
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator

Tipo = Literal["entrega", "ocorrencia", "reclamacao", "indeterminado"]
Prioridade = Literal["baixa", "media", "alta", "critica"]
Tom = Literal["neutro", "urgente", "insatisfeito", "indeterminado"]

class Solicitacao(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    mensagem: str = Field(min_length=1, max_length=12000)

class Triagem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    tipo: Tipo
    codigo: str | None
    cliente: str | None
    tom: Tom
    prioridade: Prioridade
    resumo: str = Field(min_length=1)
    proxima_acao: str = Field(min_length=1)
    intervencao_humana: bool
    justificativa: str = Field(min_length=1)
    confianca: float = Field(ge=0, le=1)
    campos_ausentes: list[str]
    falhas: list[str]

    @model_validator(mode="after")
    def validar_segurança(self):
        # A IA não pode sugerir ação autônoma em casos críticos ou incompletos.
        if (self.falhas or self.prioridade == "critica" or self.tipo == "indeterminado") and not self.intervencao_humana:
            raise ValueError("Caso inseguro deve ser encaminhado à revisão humana")
        for campo in ("codigo", "cliente"):
            if getattr(self, campo) is None and campo not in self.campos_ausentes:
                raise ValueError(f"Campo ausente não declarado: {campo}")
        return self

class Perfil(BaseModel):
    nome: str
    modelo: str
    contexto_maximo: int = Field(gt=0)
    temperature: float = Field(ge=0, le=2)
    top_p: float = Field(gt=0, le=1)
    max_tokens: int = Field(gt=0)
    stop_sequences: list[str] = Field(default_factory=list)
    seed: int = 42
    custo_entrada_milhao: float | None = Field(default=None, ge=0)
    custo_saida_milhao: float | None = Field(default=None, ge=0)

class Registro(BaseModel):
    perfil: str
    modelo: str
    tentativa: int
    latencia_ms: float
    status: Literal["ok", "timeout", "invalido", "limite", "provedor"]
    tokens_entrada: int | None = None
    tokens_saida: int | None = None
    custo_estimado: float | None = None

class Resultado(BaseModel):
    triagem: Triagem | None
    tentativas: list[Registro]
    fallback: bool = False
    erro: str | None = None

class FerramentaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    operacao: Literal["consultar_status", "buscar_coleta", "registrar_ocorrencia", "calcular_prioridade", "encaminhar_humano"]
    codigo: str | None = None
    descricao: str | None = None

class FerramentaSaida(BaseModel):
    sucesso: bool
    dados: dict[str, str] = Field(default_factory=dict)
    erro: str | None = None
