# Módulo 09 — DevOps para Backend

Endpoint /api/v1/janelas: CRUD com data, início/fim, capacidade máxima e ocupada,
status derivado (disponivel/lotada/cancelada). DELETE desativa logicamente.
Endpoint /api/v2/janelas: mesmo contrato anterior mais vagas_disponiveis.
O schema é único; criar na v1 e consultar/atualizar na v2 não duplica dados.
Config por ambiente e banco, logs sem dados sensíveis, /health informa banco,
versão, ambiente, quantidade de janelas e inicialização.

    python -m pytest tests/test_backend.py -q
    python -m filafacil.backend.bluegreen

A simulação usa duas apps (blue 1.0.0/green 1.1.0), um banco temporário, TestClient
e roteamento lógico, sem abrir portas. A troca ocorre após /health bem-sucedido.
Falha de saúde simulada rejeita a troca, mantendo ambiente ativo. Retorno ao blue
após health válido demonstra rollback. Banco compartilhado e schema compatível.
Não é deploy real nem proxy real. A troca de tráfego em produção deve usar
balanceador e preservar conexões/requests em andamento, health/readiness,
métricas, migrations expand-contract e rollback de aplicação sem apagar o banco.
Workflow localmente definido em .github/workflows/backend.yml: compilação, testes
e demonstração blue-green; não publicado e execução em GitHub ainda não verificada.
