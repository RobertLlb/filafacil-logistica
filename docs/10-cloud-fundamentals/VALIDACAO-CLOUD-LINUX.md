# Validação externa ao PC — laboratório Linux

29/12/2026, 19h59 (BRT). Demonstração sintética executada em um computador cloud Linux.
Foram transferidos somente 12 arquivos de código e configuração, com SHA-256 verificado.
Não foram transferidos banco, PDFs, manual operacional, .env, credenciais ou dados reais.

| Verificação | Resultado |
|---|---|
| Inicialização Uvicorn em Linux/Python 3.12.16 | OK |
| GET /health | HTTP 200, status ok, modo demonstracao_sintetica |
| GET /relatorio-exemplo | HTTP 200, 2 registros fictícios, 0 erros, aprovado |
| GET /coletas | HTTP 404 (rota de dados reais não incluída) |
| Relatório armazenado no storage simulado | 118 bytes, SHA-256 bd396d75bcf7d4a4777167da49909e93ab709dda105c4f247cf752ae5bcdc25c |

A execução foi em loopback do computador cloud, não em URL pública. O storage
é local ao computador cloud; não equivale ao object storage R2 real. O processo
de teste foi encerrado. O deploy público no Render ainda requer conexão da
conta/serviço, seleção explícita do plano Free e autorização da publicação
da demo sintética. Nenhum custo externo contratado, nenhum push ao GitHub.
