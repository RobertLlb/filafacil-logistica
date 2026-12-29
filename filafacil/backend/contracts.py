"""Contratos de entrada: falhas de formato são rejeitadas antes da persistência."""
from datetime import date, time
from typing import Literal
from pydantic import BaseModel, Field, model_validator, ConfigDict

class Horario(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    data: date
    inicio: time
    fim: time
    @model_validator(mode="after")
    def validar_horario(self):
        # Datas civis locais; não misturar horários com fuso explícito.
        if self.inicio.tzinfo or self.fim.tzinfo or self.inicio >= self.fim:
            raise ValueError("Informe início anterior ao fim, no mesmo dia, sem fuso.")
        return self

class DocaEntrada(Horario):
    transportadora: str = Field(min_length=1, max_length=100)
    placa: str = Field(pattern=r"^[A-Za-z0-9-]{7,10}$")
    doca: str = Field(min_length=1, max_length=40)

class DocaAtualizacao(DocaEntrada):
    status: Literal["agendado", "em_descarga", "concluido", "cancelado"] = "agendado"

class DocaStatus(BaseModel):
    status: Literal["agendado", "em_descarga", "concluido", "cancelado"]

class JanelaEntrada(Horario):
    capacidade_maxima: int = Field(gt=0, le=100000)
    capacidade_ocupada: int = Field(ge=0, le=100000)
    cancelada: bool = False
    @model_validator(mode="after")
    def validar_capacidade(self):
        if self.capacidade_ocupada > self.capacidade_maxima:
            raise ValueError("Ocupação não pode superar capacidade.")
        return self

class AnexoEntrada(BaseModel):
    # A API recebe um pequeno arquivo codificado e guarda apenas a referência.
    nome: str = Field(min_length=1, max_length=100)
    conteudo_base64: str = Field(min_length=4, max_length=1400000)
