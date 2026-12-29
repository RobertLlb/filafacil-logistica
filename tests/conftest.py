"""Testes isolados do banco e chave reais, organizados por módulo."""
import os

import pytest

os.environ["FILAFACIL_DATABASE_URL"] = "sqlite:///:memory:"
os.environ["GEMINI_API_KEY"] = "test-only-no-network"

MARCADORES_POR_ARQUIVO = {
    "test_fundamentos.py": "modulo01",
    "test_service.py": "modulo02",
    "test_repository.py": "modulo03",
    "test_banco_academico.py": "modulo03",
    "test_manifestos.py": "modulo05",
    "test_inferencia.py": "modulo06",
    "test_prompts.py": "modulo07",
    "test_backend.py": "modulo08",
    "test_cloud_fundamentos.py": "modulo10",
    "test_rag.py": "ia",
    "test_agente.py": "ia",
    "test_privacidade_ia.py": "ia",
}


def pytest_collection_modifyitems(items):
    for item in items:
        marcador = MARCADORES_POR_ARQUIVO.get(item.path.name)
        if marcador:
            item.add_marker(getattr(pytest.mark, marcador))
