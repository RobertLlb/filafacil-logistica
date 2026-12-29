"""Camada de inferência da triagem; offline por padrão."""
from .contratos import Solicitacao, Triagem, Resultado
from .provedores import ProvedorMock, ProvedorGemini
from .servico import ServicoInferencia

__all__ = ["Solicitacao", "Triagem", "Resultado", "ProvedorMock", "ProvedorGemini", "ServicoInferencia"]
