# Módulo 06 — Modelos & Inference

Implementação autônoma e offline em filafacil/ai/inferencia. As classes
Solicitacao/Triagem/Resultado definem o contrato JSON Schema. Nenhuma saída
inválida entra no domínio; códigos e clientes são confrontados com a mensagem.
A confiança do mock é heurística, não probabilidade calibrada.

## Executar no PowerShell

    python -m filafacil.ai.inferencia
    python -m filafacil.ai.inferencia --mensagem "Acidente na coleta COL-123"
    python -m filafacil.ai.inferencia --schema
    python -m filafacil.ai.inferencia --avaliar
    python -m pytest tests/test_inferencia.py -q

## Perfis e limitações

Rapido: até 4000 caracteres, temperatura 0,1, top-p 0,8, max_tokens 700;
Detalhado: até 12000 caracteres, temperatura 0, top-p 0,7, max_tokens 1200.
Ambos usam regras offline idênticas; comparam configuração e roteamento,
não qualidade de dois LLMs reais. A janela é limite local em caracteres,
não medida da janela de contexto do fornecedor. Seed 42. Stop opcional.
Criticidade, comprimento e palavras-chave acionam o detalhado.
A comparação roda com doze mensagens sintéticas e informa divergências.
Não extrapolar a acurácia obtida para clientes reais.

O adaptador Gemini aceita chave explicitamente, sem ler .env; não foi
executado nem validado por chamadas reais. Para uso real, configurar nomes
dos modelos e tarifas atuais, confirmar permissão e privacidade. Custos
não configurados retornam null, não zero fictício. Telemetria por tentativa
contém modelo, perfil, sucesso/erro, duração e tokens disponíveis, sem
conteúdo, segredos ou dados pessoais. Cache limitado é opt-in em memória.
Batch local é sequencial. Streaming não está implementado, pois a exigência
de validar o JSON completo impediria expor tokens parciais como resultado final.

Retries são limitados (máximo 3 por perfil, default 2), timeout no serviço
e transporte quando disponível. Um thread atrasado pode concluir depois
do timeout local; não repetir a mesma tentativa imediatamente. Falhas de
timeout/rate limit alternam o perfil; saída inválida recebe nova tentativa,
sem expor conteúdo a logs. Se todos falham, revisão humana. Fallback usa
segundo perfil; não substitui modelo real sem configuração explícita.

Ferramentas simuladas com contratos de entrada/saída/erro: consultar status,
buscar coleta, registrar ocorrência, calcular prioridade e encaminhar a humano.
Não executam alterações reais. O SDK Gemini não executa tools automaticamente
neste módulo; uso de ferramentas aqui é demonstração determinística. Integração
com prompts/fluxo real exige autorização e testes adicionais.

## Resultado reproduzível

12 mensagens sintéticas, quatro campos avaliados por caso. A primeira rodada
teve 40/48 campos corretos (83,33%) e 9/12 casos completos. O erro perigoso
de escolher um de dois códigos sem clarificar foi corrigido como restrição
geral do contrato, com teste independente. Rodada final: 44/48 campos
corretos (91,67%), 10/12 casos completos (83,33%) e 12/12 JSON válidos.
As duas falhas restantes são negação de atraso e uma reclamação implícita
sobre prazo expirado. Negação e linguagem indireta exigem exemplos diversos,
comparação de modelos reais e revisão humana antes de uso real. Nenhum
resultado é garantia de qualidade em produção.

O relatório AVALIACAO-OFFLINE.json contém métricas, latência numérica
observada agora, divergências e recomendação de correção. Sete testes
automatizados passaram; os cenários de falha de provedor foram testados
separadamente, não misturados ao conjunto de qualidade.
