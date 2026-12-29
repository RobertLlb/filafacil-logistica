# Módulo 08 — Cloud para Backend

Executar somente localmente, com banco separado e anexos sintéticos:

    python -m uvicorn filafacil.backend.api:create_app --factory --host 127.0.0.1 --port 8001
    python -m pytest tests/test_backend.py -q

Swagger em http://127.0.0.1:8001/docs. Endpoints /agendamentos (POST/GET), /agendamentos/{id}
(GET/PUT/DELETE), /agendamentos/{id}/status (PATCH), /agendamentos/{id}/anexo (POST) e /health.
DELETE cancela sem excluir histórico; data e horários locais, conflitos impedem reservas sobrepostas.
Anexos são pequenos arquivos codificados em base64, com extensão permitida e nome aleatório.
Banco armazena apenas referência; arquivos não são servidos publicamente.

Configuração: FILAFACIL_BACKEND_DATABASE_URL (SQLite separado por padrão, URL SQLAlchemy),
FILAFACIL_BACKEND_AMBIENTE (local), FILAFACIL_BACKEND_STORAGE (pasta privada).
O adaptador Storage é substituível; não há chamada a cloud, driver de banco gerenciado ou
SDK de storage provisionado. Não usar credenciais reais nesta etapa.

## Proposta de implantação (não executada)
- PaaS/container com duas instâncias mínimas em região única, balanceador HTTPS e health check /health (200).
- Escala horizontal 2–4 instâncias como limite inicial proposto, por CPU/latência,
  revisar com teste de carga e orçamento; não é medição ou serviço contratado.
- Banco PostgreSQL gerenciado em rede privada; usuário de runtime apenas SELECT/INSERT/UPDATE
  nas tabelas acadêmicas; migrações com identidade separada. Backup/restauração a confirmar.
- Object storage privado, com identidade de aplicação restrita ao prefixo de anexos:
  PutObject/GetObject/DeleteObject apenas para este prefixo. Sem ListBucket global,
  sem ACL pública; identidade de execução sem permissão administrativa.
- Não persistir segredos em Git. Gerenciador de segredos ou identidade de runtime.
- Logs estruturados sem corpo, placa, transportadora, tokens ou credenciais; alerta de health
  e erros. Configurar retenção e mascaramento no ambiente real.
- Antes de qualquer exposição real: definir autenticação/autorização, limites de requisição,
  verificação de conteúdo/anexo, política de retenção, migração e teste concorrente no banco gerenciado,
  revisar SQLAlchemy/driver, custos e aprovação explícita do proprietário.

O PDF exige infraestrutura externa verificável. Esta entrega implementa o backend local e
o planejamento; deploy, load balancer, IAM, autoscaling e storage real permanecem pendentes.
