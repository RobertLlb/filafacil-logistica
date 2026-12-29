"""Avaliação sintética e comparação dos perfis; sem medir qualidade real de LLM."""
import json
from pathlib import Path
from statistics import mean
from .contratos import Solicitacao
from .servico import ServicoInferencia, PERFIL_RAPIDO, PERFIL_DETALHADO

def avaliar(servico, casos, perfil=None):
    validados = campos = acertos = completos = fallback = 0
    latencias, falhas, custos = [], [], []
    por_campo = {}
    for i, caso in enumerate(casos, 1):
        r = servico.inferir(Solicitacao(mensagem=caso["mensagem"]), perfil=perfil)
        validados += r.triagem is not None
        fallback += r.fallback
        latencias.append(sum(t.latencia_ms for t in r.tentativas))
        custos.extend(t.custo_estimado for t in r.tentativas)
        dados = r.triagem.model_dump() if r.triagem else {}
        divergencias = []
        for k, esperado in caso["esperado"].items():
            certo = k in dados and dados[k] == esperado
            campos += 1
            acertos += certo
            c = por_campo.setdefault(k, {"acertos": 0, "total": 0})
            c["acertos"] += certo
            c["total"] += 1
            if not certo:
                divergencias.append({"campo": k, "esperado": esperado, "obtido": dados.get(k)})
        completos += not divergencias
        if divergencias:
            falhas.append({"caso": i, "divergencias": divergencias,
                "impacto": "Validar prioridade/classificação antes de uso operacional.", "ajuste": "Rever regras, exemplos e contrato."})
    n = len(casos)
    return {"casos": n, "json_validos_pct": 100*validados/n if n else 0,
        "acuracia_campos_pct":100*acertos/campos if campos else 0,
        "casos_corretos_pct":100*completos/n if n else 0,
        "fallback_pct":100*fallback/n if n else 0,
        "latencia_media_ms": round(mean(latencias),3) if n else None,
        "custo_estimado_total":sum(custos) if custos and all(x is not None for x in custos) else None,
        "por_campo":por_campo, "falhas":falhas,
        "observacao":"Mock sintético; latência local, não representa desempenho/custo de um LLM."}

def comparativo():
    casos=json.loads(Path(__file__).with_name("golden.json").read_text(encoding="utf-8"))
    with ServicoInferencia() as s:
        return {"roteamento":avaliar(s,casos),
                "rapido":avaliar(s,casos,PERFIL_RAPIDO),
                "detalhado":avaliar(s,casos,PERFIL_DETALHADO)}
