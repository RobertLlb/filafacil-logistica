from filafacil.ai import agente


def test_ferramenta_resumo_retorna_texto():
    resultado = agente.ferramenta_resumo()
    assert "total_coletas" in resultado


def test_ferramenta_listar_coletas_retorna_texto():
    resultado = agente.ferramenta_listar_coletas()
    assert isinstance(resultado, str)
    assert len(resultado) > 0
