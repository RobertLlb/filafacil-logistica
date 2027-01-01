# FilaFácil Logística — requisitos e arquitetura

Revisão em 29/12/2026. Foram lidos os dez PDFs originais da Escola Mundo Dev,
10 páginas cada (100 páginas). Os PDFs são referência acadêmica, não políticas
operacionais. Um projeto único, evolução incremental, sem cópias.

## Matriz de aderência e roadmap

| Módulo / referência | Requisitos e limites | Situação / próxima entrega |
|---|---|---|
| 01 Fundamentos (p. 3–5, 9) | Terminal; cadastro, listagem, filtros, status, resumo; JSON/TXT; map/filter/reduce. Sem frameworks, banco ou API. | Menu, cadastro, filtros e resumo presentes. JSON e map/filter/reduce não demonstrados na versão SQLite; recuperar histórico Git se precisar da entrega isolada. |
| 02 Software intermediário (p. 3–5, 9) | Camadas, REST externa assíncrona, JSON assíncrono, estado central de coletas/carregamento/erros/filtros, testes e Git. Sem API própria, banco ou web. | ViaCEP, serviço, validação e testes presentes; Requests síncrono e falta estado central/JSON assíncrono. |
| 03 Banco de dados (p. 3–5, 9) | ORM/tabela única; CRUD, filtros WHERE, controller/service/repository; terminal local. | SQLAlchemy/SQLite, tabela, CRUD e filtros existentes. FastAPI é extensão posterior. |
| 04 Design de software (p. 3–5, 9) | Controller -> service -> repository, coesão, baixo acoplamento, responsabilidade única; manter comportamento. Sem abstrações em excesso. | Refatoração estrutural em camadas executada; dimensão acadêmica anterior exigia arquivo local sem banco. |
| 05 DevOps (p. 3–7, 9) | Validador de manifesto JSON/CSV: pacote, rota, veículo, responsável, status; duplicatas, campos vazios, rotas problemáticas; relatório aprovado/reprovado. CI em push/PR, testes, tag, artefato/deploy simples, README. Sem cloud/Kubernetes ou produção real. | Validador e pipeline não identificados. Implementar em módulo próprio, com exemplos fictícios e consultas locais; não criar deployment real nem publicar sem autorização. |
| 06 Modelos e inferência (p. 3–9) | Triagem de entrega/ocorrência/reclamação; JSON Schema validado com tipo, código, cliente, tom, prioridade, resumo, ação, confiança, revisão humana, dados ausentes. Comparar 2+ modelos/perfis, rota automática, parâmetros, retries limitados, timeout, fallback, custo, tools definidas. Golden dataset e métricas offline, análise de falhas. | Gemini, RAG e function calling existentes; faltam contrato validado, comparação/roteamento, avaliação, resiliência e telemetria. Preparar adaptador de inferência, schema e conjunto sintético; não utilizar dados reais em testes. |
| 07 Prompt engineering & interaction (p. 3–10) | Biblioteca versionada de classificação, extração, resumo, resposta interna e transformação; objetivo/contexto/restrições/saída; few-shot positivo/ambíguo/ausente/escalonamento. Memória por caso, clarificação incremental, grounding, rubrica e retry limitado. Sem dados reais, treinamento ou fine-tuning. | Prompts embutidos e RAG presentes, mas faltam biblioteca, memória por conversa, rubricas, validação e conjunto de avaliação. |
| 08 Cloud para backend (p. 3–9) | API de agendamentos de docas: transportadora, placa, doca, data, status e cancelamento; configuração por ambiente, banco gerenciado, storage de anexos (referência no banco), /health, load balancer, auto scaling com limites, IAM mínimo e logs sem dados sensíveis. Sem frontend, microsserviços, Kubernetes ou multi-tenant. | Agendamentos e infraestrutura não identificados. Implementar domínio de docas separado, validar conflitos localmente e planejar implantação; nenhuma conta, cloud paga ou exposição pública sem autorização. |
| 09 DevOps para backend (p. 3–9) | API de janelas com CRUD, data, horários, capacidade máxima/ocupada, status; v1/v2 coexistentes e diferença documentada, banco via env, logs, /health com versão/banco/ambiente, build/test/deploy, blue-green com validação de saúde e rollback. | Não identificado. Implementar janelas e rotas versionadas no mesmo backend, simular blue-green localmente; preservar compatibilidade de schema. |
| 10 Cloud Fundamentals (p. 3–9) | Preparar aplicação, escolha justificada IaaS/PaaS/SaaS, deploy externo simples, object storage de arquivo gerado, região/zona, estimativa mensal e escalabilidade; sem credenciais no código e sem Kubernetes ou autoscaling obrigatório. | Não identificado. Realizar antes da infraestrutura do módulo 08, com dados sintéticos, orçamento e permissão para cloud. |
| Extensões posteriores | API FastAPI e IA integrada | Preservadas; não confundir a versão evoluída com uma entrega isolada dos módulos que vetam banco/API. |

Status do módulo 1: pendente, em_rota, concluida. Status do banco atual:
pendente, em_coleta, coletada, cancelada. Não migrar registros sem alinhamento.

## Organização de pastas

- main.py e api.py: pontos de entrada compatíveis.
- filafacil/controllers: terminal e HTTP.
- filafacil/services: regras de negócio.
- filafacil/persistence: modelos, sessões ORM, repository.
- filafacil/integrations: ViaCEP.
- filafacil/ai: assistente, RAG, agente.
- tests: unitários e integração isolados.
- docs/01 a 10: PDFs/evolução acadêmica; documentos/: manual operacional.
- filafacil.db, .env: arquivos locais privados, não versionar.
Fluxo: controller -> service -> repository -> SQLite. Manter a IA e as integrações
isoladas. Próximas funcionalidades: serviço de manifestos; inferência e schemas;
prompts versionados; avaliação com dataset fictício e workflow de CI simples.
Não criar pastas vazias nem arquiteturas duplicadas antes de implementar.

## Ordem de execução

1. Consolidar base e testes; confirmar histórico de módulos básicos.
2. Corrigir faltas da trilha de software, especialmente async/estado e requisitos JSON.
3. Implementar validador de manifestos, relatório, testes e pipeline CI.
4. Definir contratos de triagem, comparar dois perfis e criar roteamento/fallback.
5. Criar biblioteca de prompts, memória contextual, grounding, rubrica e retry.
6. Estudar e executar Cloud Fundamentals antes dos módulos 08 e 09: serviço simples, object storage, regiões, custos e configuração. Depois preparar API de docas e janelas, infraestrutura e blue-green em etapas separadas, com custos e segurança revisados.
7. Medir resultados offline, documentar limitações, confirmar mudança de status com
   intervenção humana antes de uso real, revisar README. Git push somente autorizado.

## Registro da reorganização

Movimentar arquivos individuais para seus pacotes e PDFs para pastas por módulo.
Atualizar imports, caminhos, dependências e README, preservar entradas. Os PDFs,
manual, banco e .env devem manter SHA-256. Testes com base em memória, sem rede.
Sem alterações no schema, nos dados ou no histórico remoto. Em caso de falha,
reverter exclusivamente os arquivos movidos e alterações desta etapa.

## Implementação — 29/12/2026

Todos os dez módulos receberam código local comentado. Consulte o painel
[ACOMPANHAMENTO.html](ACOMPANHAMENTO.html) e progresso.json para a situação atual,
comandos de demonstração e evidências. A matriz acima preserva o diagnóstico
da versão inicial; o painel é a fonte de status após esta rodada.

- 01/02/04: modo acadêmico JSON e integração assíncrona via mock, 6 testes.
- 03/núcleo: SQL e consultas ORM combinadas, 26 testes.
- 05: manifestos e artefato CI, 12 testes.
- 06: dois perfis simulados, 7 testes e 12 casos de avaliação offline.
- 07: biblioteca de prompts e fluxo simulado, 8 testes.
- 08/09: API de docas e janelas, health, blue-green simulado, 5 testes.
- 10: demo cloud e contrato de storage, 8 testes.
- Proteção IA: RAG acadêmico local e agente consultivo, 3 testes.
- Total integrado: 75 testes aprovados. Cloud real, publicação e CI remoto
  permanecem pendentes; não há alegação de aprovação externa.

Atualização 29/12, 20h09: mais três testes do diagnóstico Gemini, total **78 aprovados**. Consulta real de metadados HTTP 200; geração real e nível de cobrança não verificados. [Relatório detalhado](RELATORIO-TESTES.html).
