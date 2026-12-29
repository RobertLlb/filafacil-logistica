"""Integração isolada: mock padrão e ViaCEP somente quando selecionado."""
import asyncio
import json
import re
from urllib.request import urlopen
from urllib.error import URLError


class ErroAPI(Exception):
    """CEP inválido ou indisponibilidade do provedor, sem alterar estado local."""


def normalizar_cep(cep):
    if not re.fullmatch(r"[0-9]{5}-?[0-9]{3}", cep.strip()):
        raise ValueError("Informe um CEP com oito dígitos.")
    return cep.replace("-", "").strip()


class CepMock:
    """Resposta fictícia controlada, sem chamadas externas."""
    async def consultar(self, cep):
        cep = normalizar_cep(cep)
        await asyncio.sleep(0)
        if cep == "00000000":
            raise ErroAPI("CEP não encontrado na simulação.")
        return {"cep": cep, "logradouro": "Rua Exemplo", "bairro": "Centro",
                "localidade": "Cidade Exemplo", "uf": "ES"}


class ViaCEP:
    """O serviço aguardará conclusão ou erro antes de persistir a coleta."""
    def _consultar(self, cep):
        try:
            with urlopen(f"https://viacep.com.br/ws/{cep}/json/", timeout=8) as resposta:
                dados = json.load(resposta)
        except (URLError, OSError, ValueError) as erro:
            raise ErroAPI("Falha na consulta do ViaCEP. Tente novamente.") from erro
        if not isinstance(dados, dict) or dados.get("erro") or not dados.get("localidade"):
            raise ErroAPI("CEP não encontrado ou resposta incompleta.")
        return {k: str(dados.get(k, "")) for k in ("cep", "logradouro", "bairro", "localidade", "uf")}

    async def consultar(self, cep):
        return await asyncio.to_thread(self._consultar, normalizar_cep(cep))
