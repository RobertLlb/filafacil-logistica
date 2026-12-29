import rag


def test_pontuar_conta_palavras_em_comum():
    assert rag.pontuar("prazo coleta alta", "coleta de prioridade alta") == 2


def test_buscar_trechos_encontra_manual():
    trechos = rag.buscar_trechos("prazo prioridade alta despacho")
    assert len(trechos) > 0
    assert trechos[0]["fonte"] == "manual-operacao.txt"


def test_pergunta_fora_do_manual(monkeypatch):
    monkeypatch.setattr(rag, "buscar_trechos", lambda pergunta: [])
    resultado = rag.responder_com_documentos("qualquer pergunta")
    assert resultado["fontes"] == []