# Guia de testes por módulo

Use este guia para validar uma etapa por vez, sem precisar rodar
tudo nem misturar os módulos. Todos os testes usam banco em memória,
dados fictícios e mocks: nenhum provedor externo é chamado.

## Comandos rápidos

| Objetivo | Comando |
|---|---|
| Testar tudo | `py -m pytest -q` |
| Ver a lista sem executar | `py -m pytest --collect-only -q` |
| Um módulo | `py -m pytest -m modulo01 -v` |
| Um arquivo | `py -m pytest tests/test_fundamentos.py -v` |
| Um teste específico | `py -m pytest tests/test_service.py::test_resumo_operacional -v` |
| Parar no primeiro erro | `py -m pytest -x -v` |
| Repetir só os que falharam | `py -m pytest --lf -v` |

## Mapa dos módulos

| Módulo | Tema | Testes | Comando |
|---|---|---|---|
| 01 | Fundamentos: coletas no terminal, filtros, resumo, persistência | `tests/test_fundamentos.py` | `py -m pytest -m modulo01 -v` |
| 02 | Intermediário: serviços, validações e regras de negócio | `tests/test_service.py` | `py -m pytest -m modulo02 -v` |
| 03 | Banco de dados: repository, ORM, CRUD e filtros | `tests/test_repository.py`, `tests/test_banco_academico.py` | `py -m pytest -m modulo03 -v` |
| 04 | Design de software: camadas controller, service e persistence | Cobertura indireta pelos módulos 01 a 03 | `py -m pytest -m "modulo01 or modulo02 or modulo03" -v` |
| 05 | DevOps: manifestos e artefatos | `tests/test_manifestos.py` | `py -m pytest -m modulo05 -v` |
| 06 | Modelos e inferência | `tests/test_inferencia.py` | `py -m pytest -m modulo06 -v` |
| 07 | Prompt engineering | `tests/test_prompts.py` | `py -m pytest -m modulo07 -v` |
| 08 | Cloud e backend: API, contratos e estratégias de deploy | `tests/test_backend.py` | `py -m pytest -m modulo08 -v` |
| 09 | DevOps para backend | Cobertura indireta pelos módulos 05 e 08 | `py -m pytest -m "modulo05 or modulo08" -v` |
| 10 | Cloud fundamentals | `tests/test_cloud_fundamentos.py` | `py -m pytest -m modulo10 -v` |
| IA | Assistente, RAG, agente e privacidade | `tests/test_rag.py`, `tests/test_agente.py`, `tests/test_privacidade_ia.py` | `py -m pytest -m ia -v` |

## Como estudar módulo a módulo

1. Leia o PDF e o `IMPLEMENTACAO.md` do módulo em `docs/`.
2. Rode só os testes daquele módulo com o comando da tabela.
3. Se algum falhar, rode o arquivo isolado com `-x -v` para ver o
   primeiro erro com calma.
4. Corrija, rode o módulo de novo e só então avance.
5. Antes de concluir qualquer etapa, rode tudo: `py -m pytest -q`.

## Testes manuais complementares

- Terminal: `py main.py` e percorra o menu de coletas.
- API: `py -m uvicorn api:app --reload` e abra
  http://127.0.0.1:8000/docs para testar cada endpoint.
- Assistente e agente exigem a chave real no `.env`; os testes
  automatizados nunca chamam o provedor externo.
