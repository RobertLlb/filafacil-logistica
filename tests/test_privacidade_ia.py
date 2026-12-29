"""A trilha acadêmica não é enviada ao provedor durante RAG operacional."""
from filafacil.ai import agente, rag

def test_agente_somente_consultivo():
    assert agente.ferramenta_atualizar_status not in agente.FERRAMENTAS

def test_embeddings_nunca_recebem_academicos(monkeypatch, tmp_path):
    manual=tmp_path/"manual"; manual.mkdir()
    docs=tmp_path/"docs"; docs.mkdir()
    (manual/"manual.txt").write_text("Política de coleta fictícia",encoding="utf-8")
    (docs/"estudo.txt").write_text("Material acadêmico sintético",encoding="utf-8")
    monkeypatch.setattr(rag,"PASTA_DOCUMENTOS",manual)
    monkeypatch.setattr(rag,"PASTA_DOCS",docs)
    monkeypatch.setattr(rag,"_cache_trechos",None)
    enviados=[]
    monkeypatch.setattr(rag,"gerar_embedding",lambda texto: enviados.append(texto) or [1.0,0.0])
    assert len(rag.trechos_com_embedding())==1
    assert enviados==["Política de coleta fictícia"]
    assert rag.buscar_trechos("acadêmico",corpus="academico")[0]["fonte"]=="estudo.txt"

def test_fallback_sem_modelo(monkeypatch, tmp_path):
    monkeypatch.setattr(rag,"buscar_trechos_semantico",lambda pergunta: [{"fonte":"manual.txt","texto":"Texto fictício"}])
    def falhar(*args): raise RuntimeError("offline")
    monkeypatch.setattr(rag,"perguntar_ia",falhar)
    resultado=rag.responder_com_documentos("teste")
    assert resultado["fontes"]==["manual.txt"]
    assert "Texto fictício" in resultado["resposta"]
