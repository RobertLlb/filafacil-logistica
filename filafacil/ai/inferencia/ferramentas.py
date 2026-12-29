"""Ferramentas simuladas; nunca alteram registros ou acionam serviços reais."""
from .contratos import FerramentaEntrada, FerramentaSaida

def executar_ferramenta(entrada: FerramentaEntrada) -> FerramentaSaida:
    if entrada.operacao in ("consultar_status", "buscar_coleta"):
        if entrada.codigo != "TESTE-001":
            return FerramentaSaida(sucesso=False, erro="Código não localizado na base fictícia.")
        return FerramentaSaida(sucesso=True, dados={"codigo": "TESTE-001", "status": "em_coleta", "origem": "simulada"})
    if entrada.operacao == "calcular_prioridade":
        texto = (entrada.descricao or "").casefold()
        prioridade = "alta" if any(x in texto for x in ("atraso", "urgente", "avaria")) else "media"
        return FerramentaSaida(sucesso=True, dados={"prioridade": prioridade, "origem": "simulada"})
    if not entrada.descricao:
        return FerramentaSaida(sucesso=False, erro="Informe a descrição.")
    # A simulação devolve intenção, não confirma execução nem cria protocolo real.
    return FerramentaSaida(sucesso=True, dados={"acao": entrada.operacao, "modo": "simulado; nenhuma alteração"})
