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
- Pytest — 12 testes automatizados

## Arquitetura

O projeto é organizado em camadas, com responsabilidades separadas:

- `main.py` — interface de terminal com menu interativo
- `api.py` — endpoints REST reaproveitando as mesmas regras
- `service.py` — regras de negócio e validações
- `repository.py` — único acesso ao banco de dados
- `models.py` — tabela de coletas mapeada no ORM
- `integracao.py` — consulta de CEP na ViaCEP
- `assistente.py` — chamadas ao modelo Gemini
- `rag.py` — busca semântica em documentos com similaridade de cosseno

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
