# Módulos 01, 02 e 04 — implementação acadêmica
O modo acadêmico usa apenas a biblioteca padrão Python, sem banco de dados, framework, API própria ou interface web. O módulo mantém isolamento do motor SQLite, não converte o banco oficial e não modifica dados existentes.

- Módulo 01: menu terminal, cadastro, listagem, filtros, status, resumo e persistência JSON. map/filter/reduce utilizados naturalmente no resumo e filtros.
- Módulo 02: estado centralizado (coletas, carregamento, erro por origem, filtros); E/S de arquivo e REST externas aguardadas com asyncio.to_thread. Mock local padrão, ViaCEP opcional mediante escolha explícita; teste não usa internet.
- Módulo 04: controller (entrada), service (regras e estado), repository (JSON), integração (CEP). Não há acoplamento a FastAPI ou ORM.

## Executar
Na raiz do projeto:

    python -m filafacil.fundamentos --modo basico
    python -m filafacil.fundamentos --modo intermediario
    python -m filafacil.fundamentos --modo intermediario --cep viacep

O último comando consulta serviço público com o CEP fornecido; não foi utilizado em testes. Os modos armazenam arquivos JSON próprios ignorados pelo Git, não tocam no SQLite oficial. Para experimentar com arquivo separado: passe --arquivo caminho.json.

    python -m pytest tests/test_fundamentos.py -q

Sem instalação ou credenciais adicionais. O algoritmo de geração de ID usa maior ID remanescente + 1, adequado ao escopo básico, podendo reutilizar ID de coleta excluída no fim da sequência. Escrita atômica, mas não há proteção entre múltiplos processos (uso individual via terminal).
