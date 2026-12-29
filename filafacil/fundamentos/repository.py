"""Somente acesso ao arquivo JSON; não conhece terminal ou regras de negócio."""
import asyncio
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


class ErroArquivo(Exception):
    """A persistência falhou, sem sobrescrever o último estado válido."""


class RepositorioJSON:
    def __init__(self, caminho):
        self.caminho = Path(caminho)

    def carregar(self):
        # A primeira execução começa vazia; arquivo inválido não é tratado como vazio.
        try:
            texto = self.caminho.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        except OSError as erro:
            raise ErroArquivo("Não foi possível ler o arquivo.") from erro
        try:
            dados = json.loads(texto)
            campos = {"id", "nome_cliente", "endereco", "quantidade_pacotes", "prioridade", "status"}
            if not isinstance(dados, list) or any(
                not isinstance(item, dict)
                or not campos.issubset(item)
                or type(item["id"]) is not int
                or item["id"] < 1
                or any(not isinstance(item[k], str) or not item[k].strip() for k in ("nome_cliente", "endereco"))
                or type(item["quantidade_pacotes"]) is not int
                or item["quantidade_pacotes"] <= 0
                or item["prioridade"] not in {"baixa", "media", "alta"}
                or item["status"] not in {"pendente", "em_rota", "concluida"}
                for item in dados
            ) or len({item["id"] for item in dados}) != len(dados):
                raise ValueError("Formato de coletas inválido")
            return dados
        except (ValueError, TypeError) as erro:
            raise ErroArquivo("Arquivo JSON inválido; os dados existentes foram preservados.") from erro

    def salvar(self, coletas):
        # Só substituímos o arquivo após escrever todo o conteúdo no mesmo diretório.
        # Isso evita perda da versão anterior diante de falha de escrita.
        temporario = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.caminho.parent,
                                    delete=False, suffix=".tmp") as arquivo:
                temporario = Path(arquivo.name)
                json.dump(coletas, arquivo, ensure_ascii=False, indent=2)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            os.replace(temporario, self.caminho)
            temporario = None
        except (OSError, TypeError, ValueError) as erro:
            raise ErroArquivo("Não foi possível salvar as coletas.") from erro
        finally:
            if temporario is not None:
                temporario.unlink(missing_ok=True)

    async def carregar_async(self):
        # Arquivo local é E/S bloqueante: delegamos ao threadpool do asyncio.
        return await asyncio.to_thread(self.carregar)

    async def salvar_async(self, coletas):
        await asyncio.to_thread(self.salvar, coletas)
