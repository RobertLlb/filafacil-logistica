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