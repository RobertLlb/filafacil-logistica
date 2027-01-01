# Estudo do Módulo 01 — Fundamentos

Objetivo: entender cada decisão do sistema de coletas no terminal,
saber explicar em entrevista e conseguir alterar o código sem quebrar.

## Mapa do módulo

| Arquivo | Responsabilidade | Conceitos |
|---|---|---|
| `filafacil/fundamentos/controller.py` | Menu e entrada do usuário | input, laços, conversão de tipos |
| `filafacil/fundamentos/service.py` | Regras de negócio e estado | funções, validação, filter/map/reduce, dataclass |
| `filafacil/fundamentos/repository.py` | Persistência em JSON | arquivos, json, escrita atômica, exceções próprias |
| `filafacil/fundamentos/integracao.py` | Consulta de CEP | API externa, mock, tratamento de erro |
| `tests/test_fundamentos.py` | Prova de comportamento | pytest, tmp_path, monkeypatch, parametrize |

## Fluxo de uma coleta

1. O controller recebe os dados digitados.
2. O service valida nome, endereço, pacotes e prioridade.
3. O service gera o ID e monta o dicionário da coleta.
4. O repository grava a lista completa em JSON.
5. Só depois da gravação o estado em memória é atualizado.
6. Listagem, filtros e resumo leem do estado, sem tocar o arquivo.

## Conceitos para dominar

- **Validação na borda da regra:** `validar_cadastro` normaliza
  espaços e caixa antes de conferir; entrada inválida levanta
  `ValueError` com mensagem clara.
- **filter:** `filtrar` combina status, prioridade e nome num único
  predicado; critério `None` significa "não filtrar por isso".
- **map + reduce:** `resumir` extrai os pacotes com `map` e soma com
  `reduce`, sem alterar as coletas originais.
- **Estado centralizado:** a dataclass `Estado` guarda coletas,
  carregamento, último erro e filtros num lugar só.
- **Consistência:** se a gravação falhar, a memória não muda. O teste
  `test_falha_gravacao_nao_altera_memoria` prova isso.
- **Arquivo corrompido:** JSON inválido levanta `ErroArquivo` e o
  arquivo original é preservado, nunca sobrescrito em silêncio.
- **ID simples:** maior ID existente + 1. Limitação conhecida: pode
  reutilizar o ID de uma coleta excluída no fim da sequência.

## Roteiro de estudo

1. Rode o modo básico com arquivo separado e cadastre 3 coletas.
2. Filtre por status, prioridade e nome; confira o resumo.
3. Feche, reabra e confirme que os dados voltaram do JSON.
4. Rode `py -m pytest -m modulo01 -v` e leia cada teste.
5. Quebre de propósito: cadastre pacotes 0 e prioridade inválida.
6. Edite o JSON à mão, corrompa e veja o erro tratado.

## Exercícios

1. Adicione o filtro por quantidade mínima de pacotes em `filtrar`
   e um teste para ele.
2. Faça `resumir` devolver também a coleta mais antiga pendente.
3. Troque a geração de ID para nunca reutilizar IDs, guardando o
   próximo ID no próprio JSON.
4. Explique, com suas palavras, por que o controller não grava o
   arquivo diretamente.

## Perguntas de entrevista

- Por que separar controller, service e repository?
- Qual a diferença entre estado em memória e persistência?
- Como você garante que uma falha de gravação não corrompe o estado?
- Quando filter/map/reduce ajuda e quando uma compreensão de lista
  é mais legível?
- Quais são os limites de persistir em JSON e quando migrar para
  um banco relacional?
