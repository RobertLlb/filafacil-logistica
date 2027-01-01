"""Testa o diagnóstico sem rede; chave fictícia e resposta simulada."""
from filafacil.ai.gemini_check import consultar,CATALOGO

def test_chave_ausente_nao_chama():
    def proibido(*a,**k):raise AssertionError("Não deveria consultar")
    assert consultar(None,proibido)["status"]=="chave_ausente"

def test_catalogo_nao_publica_chave():
    class Resposta:
        status_code=200
        def json(self):
            return {"models":[{"name":"models/gemini-2.5-flash","supportedGenerationMethods":["generateContent"]}]}
    def fake(url,**kwargs):
        assert url==CATALOGO and kwargs["headers"]["x-goog-api-key"]=="CHAVE-FICTICIA"
        assert not kwargs["allow_redirects"]
        return Resposta()
    resultado=consultar("CHAVE-FICTICIA",fake)
    assert resultado["autenticado"] and resultado["modelos_retornados"]==1
    assert "CHAVE-FICTICIA" not in str(resultado)
    assert not resultado["inferencia_real_testada"]

def test_erro_nao_publica_dados_sensiveis():
    def fake(*a,**k):raise RuntimeError("segredo-ficticio")
    resposta=consultar("segredo-ficticio",fake)
    assert resposta["status"]=="RuntimeError"
    assert "segredo-ficticio" not in str(resposta)
