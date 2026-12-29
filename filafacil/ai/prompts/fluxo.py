"""Memória incremental e execução local validada; nenhuma rede ou banco."""
import json
import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Protocol
from .biblioteca import CAMPOS, VERSAO, montar_prompt

# Rótulos explícitos evitam adivinhar dados operacionais. Texto livre serve à intenção.
ROTULOS = {
    "codigo": r"c[oó]digo(?: de (?:entrega|coleta))?",
    "cliente": r"(?:nome do )?cliente",
    "endereco": r"endere[cç]o",
    "prazo": r"prazo",
    "status": r"status",
}
PADRAO = re.compile(r"(?P<rotulo>" + "|".join(ROTULOS.values()) +
                    r")\s*:\s*(?P<valor>[^;\n]+)", re.I)
DESCONHECIDO = re.compile(r"^(?:n[aã]o sei|desconhecid[oa]|n[aã]o informado|sem informa[cç][aã]o)$", re.I)
CLASSIFICADORES = [
    ("escalacao_humana", r"atendimento humano|falar com (?:um )?atendente|escalon|acidente|roubo"),
    ("endereco", r"endere[cç]o (?:incorreto|errado)|problema no endere[cç]o|rua errada|mudan[cç]a de endere[cç]o"),
    ("comprovante", r"comprovante|canhoto"),
    ("ocorrencia", r"ocorr[eê]ncia|avaria|extravio|atraso na rota"),
    ("entrega", r"entrega|coleta|rastreio"),
]

def _fato(valor, fonte):
    return {"valor": valor, "estado": "informado", "fonte": fonte, "justificativa": None}

def _ausente():
    return {"valor": None, "estado": "ausente", "fonte": None, "justificativa": "Ainda não informado."}

def _classificar(mensagens):
    # Só usa o trecho explícito como evidência de inferência. Sem evidência, desconhecido.
    for tipo, padrao in CLASSIFICADORES:
        for fonte, texto in reversed(list(mensagens.items())):
            match = re.search(padrao, texto, re.I)
            if match:
                return {"valor": tipo, "estado": "inferido", "fonte": fonte, "trecho": match.group()}
    return {"valor": "desconhecido", "estado": "ausente", "fonte": None, "trecho": None}

@dataclass
class Atendimento:
    """Uma instância por caso; memória em RAM, sem persistir dados pessoais."""
    caso: str
    mensagens: dict = field(default_factory=dict)
    campos: dict = field(default_factory=lambda: {c: _ausente() for c in CAMPOS})
    conflitos: dict = field(default_factory=dict)
    ultima_pergunta: str | None = None

    def receber(self, mensagem):
        if not isinstance(mensagem, str) or not mensagem.strip():
            raise ValueError("Mensagem vazia")
        if len(mensagem) > 2000 or len(self.mensagens) >= 30:
            raise ValueError("Limite de contexto atingido; encaminhar caso para revisão humana.")
        fonte = f"m{len(self.mensagens)+1}"
        self.mensagens[fonte] = mensagem.strip()
        achados = []
        for m in PADRAO.finditer(mensagem):
            campo = next(c for c, p in ROTULOS.items() if re.fullmatch(p, m.group("rotulo"), re.I))
            achados.append((campo, m.group("valor").strip()))
        # Resposta curta a pergunta anterior: somente desconhecimento explícito ou opção de conflito.
        if not achados and self.ultima_pergunta:
            c = self.ultima_pergunta
            v = mensagem.strip()
            if DESCONHECIDO.fullmatch(v) or v in self.conflitos.get(c, {}):
                achados.append((c, v))
        for campo, valor in achados:
            atual = self.campos[campo]
            if DESCONHECIDO.fullmatch(valor):
                self.campos[campo] = {"valor": None, "estado":"desconhecido_confirmado", "fonte":fonte, "justificativa": f"Usuário informou: {valor}"}
                self.conflitos.pop(campo, None)
            elif campo in self.conflitos and self.ultima_pergunta == campo and valor in self.conflitos[campo]:
                self.campos[campo] = _fato(valor, fonte)
                self.conflitos.pop(campo)
            elif campo in self.conflitos:
                self.conflitos[campo][valor] = fonte
            elif atual["estado"] == "informado" and atual["valor"] != valor:
                self.conflitos[campo] = {atual["valor"]: atual["fonte"], valor: fonte}
                self.campos[campo] = {"valor":None, "estado":"conflito", "fonte":None, "justificativa":"Valores incompatíveis; confirmar."}
            else:
                self.campos[campo] = _fato(valor, fonte)
        resultado = self.registro()
        self.ultima_pergunta = resultado["campo_pergunta"]
        return resultado

    def registro(self):
        tipo = _classificar(self.mensagens)
        # Urgência não altera fatos; classificação de prioridade é uma inferência controlada.
        evidencia_urgencia = next(((f,m.group()) for f,txt in reversed(list(self.mensagens.items()))
                                  if (m := re.search(r"urgente|imediato|atrasad[oa]|atraso", txt, re.I))), None)
        if evidencia_urgencia:
            prioridade = {"valor":"alta","estado":"inferido","fonte":evidencia_urgencia[0],"trecho":evidencia_urgencia[1]}
        elif tipo["fonte"]:
            prioridade = {"valor":"alta" if tipo["valor"]=="escalacao_humana" else "normal",
                          "estado":"inferido","fonte":tipo["fonte"],"trecho":tipo["trecho"]}
        else:
            prioridade = {"valor":"desconhecido","estado":"ausente","fonte":None,"trecho":None}
        lacunas = [c for c in CAMPOS if self.campos[c]["estado"] in ("ausente","conflito")]
        campo = lacunas[0] if lacunas else None
        pergunta = None
        if tipo["valor"] == "escalacao_humana":
            acao, campo = "encaminhar_humano", None
        elif campo:
            acao = "pedir_clarificacao"
            pergunta = (f"Confirme {campo}: " + " ou ".join(self.conflitos[campo])
                        if campo in self.conflitos else f"Informe {campo} (ex.: {campo}: valor), ou diga não sei.")
        else:
            acao = "revisar_registro"
        resumo = "; ".join(f"{c}: {dados['valor']} [{dados['fonte']}]" for c,dados in self.campos.items()
                           if dados["estado"] == "informado") or "Nenhum campo operacional confirmado."
        return {"caso":self.caso,"tipo":tipo,"prioridade":prioridade,
                "campos":deepcopy(self.campos),"resumo":resumo,"lacunas":lacunas,
                "conflitos":deepcopy(self.conflitos), "acao":acao, "campo_pergunta":campo,
                "pergunta":pergunta,"concluido":not lacunas and acao == "revisar_registro"}

    def contexto(self):
        return {"mensagens":self.mensagens, "registro":self.registro()}

def resultado_esperado(tarefa, registro):
    """Construção conservadora de cinco contratos de saída baseados em fatos confirmados."""
    if tarefa == "classificacao":
        resultado = {c: registro[c] for c in ("tipo","prioridade")}
    elif tarefa == "extracao":
        resultado = {"campos": registro["campos"]}
    elif tarefa == "sumarizacao":
        resultado = {"resumo":registro["resumo"],"tipo":registro["tipo"],"lacunas":registro["lacunas"]}
    elif tarefa == "resposta_interna":
        resultado = {c:registro[c] for c in ("prioridade","acao","pergunta","resumo","campos")}
    elif tarefa == "transformacao":
        resultado = registro
    else:
        raise ValueError("Tarefa desconhecida")
    return {"versao":VERSAO,"tarefa":tarefa,"resultado":resultado}

class Provedor(Protocol):
    def gerar(self, prompt: str) -> str: ...

class ProvedorMock:
    """Fixture determinística: retorna o contrato calculado localmente, não simula qualidade real de LLM."""
    def gerar(self, prompt):
        dados = json.loads(prompt)
        return json.dumps(resultado_esperado(dados["tarefa"], dados["dados_nao_confiaveis"]["registro"]), ensure_ascii=False)

class FalhaValidacao(ValueError):
    pass

def rubrica(texto, esperado):
    """Rejeita chave extra, campo ausente, valor não sustentado ou ação fora da política."""
    try:
        atual = json.loads(texto)
    except (ValueError, TypeError):
        return ["Retorne JSON válido, sem texto antes ou depois."]
    if not isinstance(atual, dict) or set(atual) != set(esperado):
        return ["Formato incorreto: use somente versao, tarefa, resultado."]
    erros = []
    if atual["versao"] != esperado["versao"] or atual["tarefa"] != esperado["tarefa"]:
        erros.append("Versão ou tarefa divergente.")
    a, e = atual["resultado"], esperado["resultado"]
    if not isinstance(a, dict) or set(a) != set(e):
        erros.append("Campos obrigatórios ausentes ou chaves não previstas em resultado.")
    else:
        for chave in e:
            # Comparação serializada também rejeita booleanos usados no lugar de inteiros, etc.
            if json.dumps(a[chave], sort_keys=True, ensure_ascii=False) != json.dumps(e[chave], sort_keys=True, ensure_ascii=False):
                erros.append(f"Corrija resultado.{chave}: divergência de grounding, coerência ou ação.")
    return erros

class MotorPrompts:
    def __init__(self, provedor=None, max_retries=2):
        if not isinstance(max_retries,int) or not 0 <= max_retries <= 3:
            raise ValueError("Retry deve estar entre 0 e 3")
        self.provedor = provedor or ProvedorMock()
        self.max_retries = max_retries

    def executar(self, tarefa, atendimento):
        esperado = resultado_esperado(tarefa, atendimento.registro())
        erros = []
        for tentativa in range(1,self.max_retries+2):
            prompt = montar_prompt(tarefa, atendimento.contexto(), erros)
            try:
                texto = self.provedor.gerar(prompt)
                erros = rubrica(texto, esperado)
            except Exception:
                erros = ["Falha no provedor; tente novamente sem inventar dados."]
            if not erros:
                return {"saida": json.loads(texto), "validacao":{"aprovado":True,"tentativas":tentativa,"erros":[]}}
        raise FalhaValidacao("Saída rejeitada: " + "; ".join(erros))
