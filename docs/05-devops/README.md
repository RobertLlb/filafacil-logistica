# Módulo 05 — DevOps Fundamentals

Validador acadêmico independente, em Python padrão (sem banco, web, frameworks ou cloud). Os exemplos são inteiramente fictícios.

## Contrato e execução

JSON: lista de objetos. CSV: cabeçalho obrigatório. Colunas canônicas: pacote, rota, veiculo, responsavel e status. Valores devem ser textos não vazios. A identificação de duplicatas usa o código do pacote sem espaços externos e sem distinção entre maiúsculas/minúsculas. Status não possui enumeração obrigatória no enunciado; a validação apenas exige preenchimento. O índice de registro começa em 1 (não corresponde necessariamente à linha física de CSV).

Na raiz do projeto:

    python -m filafacil.manifestos docs/05-devops/manifesto-aprovado.json
    python -m filafacil.manifestos docs/05-devops/manifesto-reprovado.csv
    python -m filafacil.manifestos docs/05-devops/manifesto-aprovado.json --relatorio relatorio.json
    python -m pytest -q tests/test_manifestos.py

Retornos: 0 aprovado; 1 reprovado por validação; 2 erro de leitura, formato ou escrita. Relatório JSON apresenta quantidade de registros, problemas, seus códigos e status final.

## Integração e entrega contínuas

O workflow .github/workflows/manifestos.yml roda em pushes e pull requests: instala pytest, compila o módulo, executa testes isolados, valida o manifesto sintético e empacota o validador. Se qualquer etapa falhar, não gera a entrega. Sem deploy em servidor nem acesso a dados reais.

Geração local, em destino ainda inexistente:

    python -m filafacil.manifestos.artefato artifacts/manifestos.zip

A geração é determinística para as mesmas fontes; inclui somente arquivos enumerados, sem PDF, banco, .env ou dados reais. Para usar o ZIP, extraia e execute o comando de validação a partir da raiz extraída. O artefato gerado na ação poderá ser baixado na página da execução do GitHub Actions.

## Estado de validação

Implementação e testes locais; a execução remota do workflow depende de publicação autorizada. Commit, tag de versão e push não foram realizados, nem foi configurada implantação produtiva.
