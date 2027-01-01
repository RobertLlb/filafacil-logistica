# FilaFácil Logística

Sistema de controle de coletas com API REST e assistente de IA.
Nasceu como projeto prático de banco de dados e evoluiu para uma
aplicação completa: CRUD com ORM, integração externa, testes
automatizados, RAG com documentos e respostas geradas por modelo
de linguagem sobre dados reais.

## O que o sistema faz

- Cadastra coletas com validação e endereço montado automaticamente
  a partir do CEP, consultando a API pública ViaCEP
- Lista e filtra coletas por status, prioridade e cliente
- Atualiza status e deleta registros com verificação de existência
- Gera resumo operacional com totais por status e prioridade
- Responde perguntas sobre as coletas usando IA, com base nos
  dados reais do banco
- Responde perguntas a partir de documentos da empresa usando RAG
  com embeddings, citando as fontes e admitindo quando não encontra
  a resposta em vez de inventar

## Tecnologias

- Python 3.14
- FastAPI e Uvicorn — API REST com documentação interativa
- SQLAlchemy — ORM sobre SQLite
- Google Gemini — modelo de linguagem e embeddings
- Requests — integração com APIs externas
- Pytest — 107 testes automatizados isolados

## Arquitetura

| Pasta | Responsabilidade |
|---|---|
| filafacil/controllers/ | Terminal e API HTTP |
| filafacil/services/ | Regras de negócio e validações |
| filafacil/persistence/ | Modelo ORM, sessão e consultas |
| filafacil/integrations/ | ViaCEP |
| filafacil/ai/ | Gemini, RAG e agente |
| tests/ | Testes isolados de banco e chave reais |
| docs/ | Enunciados e planejamento acadêmico |
| documentos/ | Base de conhecimento operacional |

main.py e api.py continuam como pontos de entrada. Banco e .env permanecem na raiz.
Consulte [requisitos e arquitetura](docs/00-ESTRUTURA-E-REQUISITOS.md) para os PDFs da trilha,
a matriz de aderência e o plano de evolução.

## Endpoints da API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/coletas` | Lista coletas, com filtros de status e prioridade |
| POST | `/coletas` | Cadastra coleta a partir do CEP |
| PATCH | `/coletas/{id}/status` | Atualiza o status |
| DELETE | `/coletas/{id}` | Remove a coleta |
| GET | `/resumo` | Resumo operacional |
| POST | `/assistente` | Pergunta sobre as coletas respondida por IA |
| POST | `/assistente/documentos` | Pergunta respondida a partir dos documentos, com fontes |
| POST | `/agente` | Agente operacional consultivo; atualize status explicitamente pela API |

## Como rodar

Instale as dependências:

    py -m pip install -r requirements.txt

Crie um arquivo `.env` na raiz do projeto com sua chave do Gemini:

    GEMINI_API_KEY=sua_chave

A chave pode ser criada gratuitamente no
[Google AI Studio](https://aistudio.google.com/apikey).
Nunca versione o arquivo `.env`.

Para usar no terminal:

    py main.py

Para subir a API:

    py -m uvicorn api:app --reload

Documentação interativa em http://127.0.0.1:8000/docs

O banco `filafacil.db` é criado automaticamente na primeira execução.

## Testes

    py -m pip install -r requirements-dev.txt
    py -m pytest -v

Os testes cobrem validações de cadastro, filtros, resumo
operacional, busca em documentos e similaridade de vetores,
sem depender de rede nem do banco real.

## Evolução do projeto

- **Módulo 1** — sistema de coletas no terminal com persistência
- **Módulo 2** — integração com API externa, resumo e testes
- **Banco de dados** — migração para SQLite com ORM e CRUD completo
- **API REST** — FastAPI reaproveitando as camadas existentes
- **IA aplicada** — assistente Gemini sobre dados reais e RAG
  semântico com embeddings e fontes citadas

## Autor

Robert Barbosa — projeto de transição para tecnologia,
unindo experiência industrial com desenvolvimento de software
e IA aplicada.

## Central acadêmica e acompanhamento

A execução local contém os dez módulos sem duplicar o projeto. Os módulos 1 e 2
possuem modo JSON independente; o banco SQLite existente continua no terminal principal.

    python -m filafacil
    python -m filafacil painel
    python -m filafacil testar

Painel local: [docs/ACOMPANHAMENTO.html](docs/ACOMPANHAMENTO.html).
O painel mostra o resultado observado dos testes e o estado individual dos módulos.

| Laboratório | Comando |
|---|---|
| 01 básico / 02 intermediário / 04 design | python -m filafacil basico / intermediario |
| 03 ORM | python -m filafacil banco |
| 05 manifestos/CI | python -m filafacil manifestos |
| 06 inferência | python -m filafacil inferencia |
| 07 prompts | python -m filafacil prompts |
| 08/09 backend local (Swagger em http://127.0.0.1:8001/docs) | python -m filafacil backend |
| 09 simulação de blue-green/rollback | python -m filafacil bluegreen |
| 10 storage local com relatório sintético | python -m filafacil cloud |

A busca acadêmica local está disponível em POST /estudos/buscar no servidor original.
Não utiliza Gemini nem envia os PDFs. O agente operacional é consultivo; mudanças
de status são feitas explicitamente pela interface ou PATCH /coletas/{id}/status.

**Limites:** 107 testes locais aprovados em 29/12/2026. Inferência e prompts são mocks
determinísticos, blue-green é simulação, CI está configurado mas ainda não executado
no GitHub. Cloud real, comparação de modelos reais e publicação dependem de
autorização e validação posterior. Nada foi publicado; foi consultado apenas o catálogo Gemini, sem geração real.

### Relatório detalhado e Gemini

    python -m filafacil.relatorio_testes
    python -m filafacil.ai.gemini_check

[Resultados de todos os testes](docs/RELATORIO-TESTES.html) e [diagnóstico Gemini](docs/06-modelos-inferencia/TESTE-GEMINI.md). O catálogo é uma consulta de metadados; a inferência externa fica opt-in.

## Interface visual
Abra Abrir FilaFacil.cmd ou execute python -m filafacil interface.
Central de controle: http://127.0.0.1:41876/
[Guia da interface](docs/INTERFACE-OPERACIONAL.md). Cenário 3D e mapa ilustrativo,
ligados aos agendamentos de docas; operação local, sem exposição à internet.

Mapa geográfico das coletas: http://127.0.0.1:41876/?view=mapa. Origem, destino e direção com persistência separada e base IBGE offline; mapa de ruas OSM opcional. IA em cartões legíveis.

Cadastro de pontos logísticos: http://127.0.0.1:41876/?view=pontos — consulte CEP, confirme posição e reutilize os pontos nas coletas, rotas e base do pátio.
