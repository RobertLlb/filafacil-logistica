"""Gera relatório real do validador com manifesto exclusivamente fictício."""

import json
import hashlib
from filafacil.manifestos.validador import validar_manifesto


def relatorio_sintetico():
    manifesto = [
        {"pacote": "DEMO-001", "rota": "R-TESTE", "veiculo": "VEICULO-DEMO",
         "responsavel": "OPERADOR-FICTICIO", "status": "pendente"},
        {"pacote": "DEMO-002", "rota": "R-TESTE", "veiculo": "VEICULO-DEMO",
         "responsavel": "OPERADOR-FICTICIO", "status": "pendente"},
    ]
    return {"origem": "dados_sinteticos", **validar_manifesto(manifesto)}


def salvar_relatorio(storage):
    # A chave deriva do conteúdo para idempotência; não contém dados pessoais.
    dados = (json.dumps(relatorio_sintetico(), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    chave = "relatorios/demo-" + hashlib.sha256(dados).hexdigest()[:16] + ".json"
    return storage.salvar(chave, dados)
