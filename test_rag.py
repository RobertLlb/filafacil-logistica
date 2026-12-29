import rag


def test_pontuar_conta_palavras_em_comum():
    assert rag.pontuar("prazo coleta alta", "coleta de prioridade alta") == 2


def test_buscar_trechos_encontra_manual():
    trechos = rag.buscar_trechos("prazo prioridade alta despacho")
    assert len(trechos) > 0
    assert trechos[0]["fonte"] == "manual-operacao.txt"


def test_pergunta_fora_do_manual(monkeypatch):
    monkeypatch.setattr(rag, "buscar_trechos_semantico", lambda pergunta: [])
    resultado = rag.responder_com_documentos("qualquer pergunta")
    assert resultado["fontes"] == []

def test_similaridade_vetores_iguais():
    assert rag.similaridade([1, 0], [1, 0]) == 1


def test_similaridade_vetores_diferentes():
    assert rag.similaridade([1, 0], [0, 1]) == 0

    