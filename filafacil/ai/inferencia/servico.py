"""Roteamento, resposta validada, retry limitado, cache e telemetria segura."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from collections import OrderedDict
from hashlib import sha256
import re
from time import perf_counter
from pydantic import ValidationError
from .contratos import Perfil, Resultado, Registro, Solicitacao, Triagem
from .provedores import ProvedorMock, LimiteProvedor

PERFIL_RAPIDO = Perfil(nome="rapido", modelo="mock-triagem-rapida", contexto_maximo=4000,
    temperature=0.1, top_p=0.8, max_tokens=700)
PERFIL_DETALHADO = Perfil(nome="detalhado", modelo="mock-triagem-detalhada", contexto_maximo=12000,
    temperature=0, top_p=0.7, max_tokens=1200)

def selecionar_perfil(solicitacao, rapido=PERFIL_RAPIDO, detalhado=PERFIL_DETALHADO):
    texto = solicitacao.mensagem.casefold()
    marcadores = ("acidente", "extravio", "avaria", "roubo", "reclama", "insatisfeit", "urgente", "risco", "não chegou")
    return detalhado if len(texto) > 350 or any(x in texto for x in marcadores) else rapido

class ServicoInferencia:
    def __init__(self, provedor=None, provedor_fallback=None, *, rapido=PERFIL_RAPIDO,
                 detalhado=PERFIL_DETALHADO, timeout_s=3, tentativas_por_perfil=2,
                 cache_maximo=0):
        if not 0 < timeout_s <= 60 or not 1 <= tentativas_por_perfil <= 3 or not 0 <= cache_maximo <= 100:
            raise ValueError("Limites de execução inválidos")
        self.provedor = provedor or ProvedorMock()
        self.fallback = provedor_fallback if provedor_fallback is not None else (ProvedorMock() if provedor is None else None)
        self.rapido, self.detalhado = rapido, detalhado
        self.timeout_s, self.max_tentativas = timeout_s, tentativas_por_perfil
        self.cache_maximo, self.cache = cache_maximo, OrderedDict()
        self.pool = ThreadPoolExecutor(max_workers=2)

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def inferir(self, solicitacao: Solicitacao, *, perfil: Perfil | None = None) -> Resultado:
        principal = perfil or selecionar_perfil(solicitacao, self.rapido, self.detalhado)
        secundario = self.rapido if principal == self.detalhado else self.detalhado
        chave = sha256((principal.nome + "\0" + solicitacao.mensagem).encode()).hexdigest()
        if chave in self.cache:
            self.cache.move_to_end(chave)
            return self.cache[chave].model_copy(deep=True)
        registros = []
        for idx, (perfil, provedor) in enumerate(((principal, self.provedor), (secundario, self.fallback or self.provedor))):
            if len(solicitacao.mensagem) > perfil.contexto_maximo:
                continue
            for tentativa in range(1, self.max_tentativas + 1):
                ini = perf_counter()
                resposta = None
                try:
                    futuro = self.pool.submit(provedor.gerar, solicitacao, perfil, self.timeout_s)
                    resposta = futuro.result(timeout=self.timeout_s)
                    triagem = Triagem.model_validate_json(resposta.texto)
                    # Códigos e clientes precisam estar na entrada; impede identificadores inventados.
                    for valor in (triagem.codigo, triagem.cliente):
                        if valor and valor.casefold() not in solicitacao.mensagem.casefold():
                            raise ValueError("Saída sem grounding")
                    codigos = {c.upper() for c in re.findall(r"\b(?:TESTE|PED|COL)-\d{3,}\b", solicitacao.mensagem, flags=re.I)}
                    if len(codigos) > 1 and (not triagem.intervencao_humana or triagem.codigo is not None):
                        raise ValueError("Múltiplos códigos exigem clarificação")
                    estado = "ok"
                except TimeoutError:
                    futuro.cancel()
                    estado = "timeout"
                except (ValidationError, ValueError):
                    estado = "invalido"
                except LimiteProvedor:
                    estado = "limite"
                except Exception:
                    # Não registrar mensagens de exceção externas, que podem conter dados sensíveis.
                    estado = "provedor"
                entrada = resposta.tokens_entrada if resposta else None
                saida = resposta.tokens_saida if resposta else None
                custo = None
                if None not in (entrada, saida, perfil.custo_entrada_milhao, perfil.custo_saida_milhao):
                    custo = (entrada*perfil.custo_entrada_milhao + saida*perfil.custo_saida_milhao)/1e6
                registros.append(Registro(perfil=perfil.nome, modelo=perfil.modelo, tentativa=tentativa,
                    status=estado, latencia_ms=round((perf_counter()-ini)*1000, 3),
                    tokens_entrada=entrada, tokens_saida=saida, custo_estimado=custo))
                if estado == "ok":
                    resultado = Resultado(triagem=triagem, tentativas=registros, fallback=idx == 1)
                    # Cache desativado por padrão (pode conter dados pessoais na memória).
                    if self.cache_maximo:
                        self.cache[chave] = resultado.model_copy(deep=True)
                        if len(self.cache) > self.cache_maximo:
                            self.cache.popitem(last=False)
                    return resultado
                # Em timeout não repetir a chamada possivelmente ainda ativa.
                if estado in ("timeout", "limite"):
                    break
        return Resultado(triagem=None, tentativas=registros, fallback=any(r.perfil != principal.nome for r in registros),
                         erro="Não foi possível validar uma resposta. Encaminhar à revisão humana.")

    def inferir_lote(self, solicitacoes):
        """Batch local sequencial, sem enviar agrupamentos a serviços externos."""
        return [self.inferir(s) for s in solicitacoes]
