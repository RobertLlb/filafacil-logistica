"""Agente consultivo; mudanças de estado devem ser feitas diretamente pelo operador."""
from google.genai import types

from filafacil.services import coletas as service
from filafacil.ai.assistente import get_cliente
from filafacil.ai.rag import responder_com_documentos


def ferramenta_listar_coletas(status: str = "") -> str:
    """Lista as coletas do sistema, opcionalmente filtrando por status.

    Args:
        status: pendente, em_coleta, coletada ou cancelada. Vazio lista todas.
    """
    if status:
        coletas = service.filtrar_por_status(status)
    else:
        coletas = service.listar_coletas()
    if len(coletas) == 0:
        return "Nenhuma coleta encontrada."
    return "\n".join(str(coleta) for coleta in coletas)


def ferramenta_resumo() -> str:
    """Retorna o resumo operacional: totais de coletas e pacotes por status e prioridade."""
    resumo = service.resumo_operacional()
    return str(resumo)


def ferramenta_documentos(pergunta: str) -> str:
    """Consulta os documentos da empresa para responder sobre regras e políticas.

    Args:
        pergunta: a dúvida sobre regras, prazos, limites ou taxas.
    """
    resultado = responder_com_documentos(pergunta)
    return resultado["resposta"]


def ferramenta_atualizar_status(coleta_id: int, novo_status: str) -> str:
    """Atualiza o status de uma coleta pelo seu ID.

    Args:
        coleta_id: identificador numérico da coleta.
        novo_status: pendente, em_coleta, coletada ou cancelada.
    """
    coleta = service.mudar_status(coleta_id, novo_status)
    return f"Status atualizado: {coleta}"


FERRAMENTAS = [
    ferramenta_listar_coletas,
    ferramenta_resumo,
    ferramenta_documentos,
]


def conversar_com_agente(mensagem):
    resposta = get_cliente().models.generate_content(
        model="gemini-2.5-flash",
        contents=mensagem,
        config=types.GenerateContentConfig(
            system_instruction=(
                "Você é o agente operacional da FilaFácil Logística. "
                "Use as ferramentas para buscar dados reais antes de responder. "
                "Nunca invente coletas, números ou regras. "
                "Não altere dados automaticamente; oriente o operador a confirmar por ação explícita. "
                "Responda em português, de forma curta e direta."
            ),
            tools=FERRAMENTAS,
        ),
    )
    return resposta.text
