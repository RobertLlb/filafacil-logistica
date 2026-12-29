# Módulo 07 — Prompt Engineering & Interaction

## Executar
Na raiz: python -m filafacil.ai.prompts
Modo de entrada manual: python -m filafacil.ai.prompts --interativo
Testes: python -m pytest tests/test_prompts.py -q

A biblioteca em biblioteca.py possui cinco tarefas versionadas, cada uma com
objetivo, contexto, restrições, formato JSON, critérios e exemplos fictícios.
fluxo.py conserva apenas o contexto do caso em memória (até 30 mensagens),
identifica campos confirmados, desconhecidos e conflitos. A resposta interna
escolhe a próxima pergunta sem repetir campos já fornecidos. A classificação
é inferência controlada com trecho de origem; os campos são fatos literais
rastreáveis pelo turno m1, m2 etc. O operador é encaminhado para revisão
humana, nunca há atualização automática de registro real.

Exemplo de mensagem: Entrega; código: FIC-01; cliente: Cliente Exemplo
Depois: endereço: Rua Fictícia; prazo: amanhã
Depois: status: pendente
É possível dizer não sei ao responder a pergunta atual ou escolher um valor
em conflito. Para maior confiabilidade, os campos são informados com rótulos
e separadores explícitos; texto livre é usado para classificação **conservadora**.
O mock não mede a qualidade de qualquer LLM real; a rubrica compara cada saída
com o contrato de fatos confirmado, e o retry transmite os erros específicos,
limitado a duas novas tentativas por padrão. Falhas persistentes são rejeitadas.
Não há chamadas de rede, envio de dados, fine-tuning ou operação real.

## Rastreabilidade com o PDF
- p. 3–5: cinco tarefas em BIBLIOTECA, saída estruturada por tarefa.
- p. 6: exemplos positivo, ambíguo, dado ausente, sem evidência, escalação.
- p. 7: Atendimento, memória incremental e perguntas.
- p. 8–9: rubrica, grounding literal, retry limitado e testes.
- p. 10: demo reproduzível e biblioteca reutilizável.

Limitação: extração determinística baseada em rótulos não interpreta linguagem
livre arbitrária, não há validação de um modelo generativo em produção.
