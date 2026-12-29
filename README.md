FilaFácil Logística — Banco de Dados com ORM

Sistema de controle de coletas em terminal, migrando o armazenamento
de arquivo JSON para banco relacional local com ORM.

Projeto prático de banco de dados: tabela relacional, CRUD completo
e filtros estruturados equivalentes a WHERE, sem SQL manual.

Tecnologias
- Python 3
- SQLAlchemy (ORM)
- SQLite (banco local)
Arquitetura
- main.py — controller: menu interativo no terminal
- service.py — regras de negócio e validações
- repository.py — único acesso ao banco de dados
- models.py — tabela de coletas mapeada no ORM
Funcionalidades
- Cadastrar coleta com validação de campos obrigatórios
- Listar todas as coletas ordenadas por ID
- Filtrar por status, prioridade e nome do cliente
- Atualizar status pelo identificador único
- Deletar coleta com verificação de existência
Como rodar

Instale a dependência: py -m pip install sqlalchemy

Execute: py main.py

O banco filafacil.db é criado automaticamente na primeira execução.

## Módulo 2 — Integração e testes
- Cadastro enriquecido com consulta de CEP na API pública ViaCEP
- Resumo operacional com totais por status e prioridade
- Testes unitários das regras de negócio com pytest
- Desenvolvimento em branch com Pull Request

Para rodar os testes: py -m pytest -v


## API REST com FastAPI

Além do terminal, o sistema roda como API:

Instale: py -m pip install fastapi uvicorn

Suba o servidor: py -m uvicorn api:app --reload

Documentação interativa: http://127.0.0.1:8000/docs

Endpoints: GET /coletas, POST /coletas, PATCH /coletas/{id}/status,
DELETE /coletas/{id} e GET /resumo.


## Assistente de IA

Endpoint POST /assistente responde perguntas sobre as coletas usando
o modelo Gemini, com base nos dados reais do banco.

Configure a chave em um arquivo .env: GEMINI_API_KEY=sua_chave

A chave pode ser criada gratuitamente no Google AI Studio https://aistudio.google.com/api-keys .


## RAG com documentos

Endpoint POST /assistente/documentos responde perguntas a partir dos
arquivos .txt da pasta documentos, citando as fontes usadas.
Se a resposta não estiver nos documentos, o assistente informa
que não encontrou em vez de inventar.