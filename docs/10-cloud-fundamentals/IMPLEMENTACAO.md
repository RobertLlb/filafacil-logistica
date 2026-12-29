# Cloud Fundamentals — laboratório local e plano de publicação

## Resultado verificável localmente

A aplicação gera um relatório do validador de manifestos usando SOMENTE dados fictícios.
O adaptador local grava o JSON em chave de objeto determinística e devolve tamanho e SHA-256.
O adaptador S3/R2 recebe um cliente injetado e foi validado com mock. Nenhum envio real
é feito automaticamente. A demo HTTP expõe apenas /health e /relatorio-exemplo,
não acessa banco original, .env, documentos nem dados de clientes.

Executar:
    python -m filafacil.cloud
    python -m uvicorn filafacil.cloud.app:app --host 127.0.0.1 --port 8070
    python -m pytest -q tests/test_cloud_fundamentos.py

## Decisão de arquitetura (proposta, ainda não provisionada)

- PaaS: Render, região Virginia (EUA), a avaliar por latência a partir do Brasil.
  A zona física é gerenciada e não selecionável no plano simples. Não alegamos latência medida.
  É mais simples que IaaS (VM com SO, patches e rede sob nossa gestão).
- SaaS: consumir serviço pronto não demonstra deploy do nosso código.
- Object storage: R2 Standard, API S3. Bucket privado, credencial limitada à escrita
  no bucket acadêmico, sem privilégios administrativos. Variáveis FILAFACIL_BUCKET,
  FILAFACIL_S3_ENDPOINT, AWS_REGION, AWS_ACCESS_KEY_ID e AWS_SECRET_ACCESS_KEY
  são fornecidas pelo ambiente autorizado, jamais pelo repositório.
- Cloud gratuito tem sistema de arquivos efêmero; a demo não pressupõe persistência
  local. SQLite real permanece no PC. Documentos/credenciais não integram a imagem.

## Estimativa, sem contratação (consulta 29/12/2026)

Cenário acadêmico: uma instância Render Free até 750 horas por mês, até 1 GB-mês
de storage R2 Standard, até 100 operações de escrita e 1000 leituras por mês.
Dentro das franquias, custo estimado de US$ 0/mês, sujeito aos limites vigentes
e exigências de cadastro/cobrança. A opção Starter de Render começa em US$ 7/mês.
O R2 Standard está programado para US$ 0,0185/GB-mês além da franquia em 2027,
com regras de transição. Render Free suspende por inatividade e não preserva disco.
Custos de tráfego, operações acima das franquias, câmbio, tributos e outros recursos
podem elevar o total. Não deixar recursos ativos desnecessariamente.

Fontes oficiais: https://render.com/pricing ; https://render.com/docs/free ;
https://render.com/docs/regions ; https://developers.cloudflare.com/r2/pricing/ ;
https://developers.cloudflare.com/changelog/post/2026-12-08-r2-pricing-update/

## Checklist de publicação (exige autorização)

1. Aprovar provedor, orçamento, acesso e destino. Não usar dados reais.
2. Configurar projeto em Render: Dockerfile.cloud-demo, região Virginia, PORT da plataforma,
   health check /health; publicar somente a demo sintética.
3. Confirmar /health e /relatorio-exemplo no endpoint externo. Se não estiver apto, não publicar.
4. Criar bucket privado R2 e credencial de menor privilégio, configurar por variáveis.
   Quando autorizado, instalar requirements-cloud.txt e executar explicitamente:
       python -m filafacil.cloud --enviar-sintetico
   Validar objeto privado e metadado SHA-256; retirar credenciais e recursos de teste.
5. Escalabilidade: primeiro medir latência/custo e depois dimensionar instância.
   Em etapa de backend, priorizar banco gerenciado, anexos no storage, health e segurança.

A imagem, a aplicação e o contrato storage estão preparados. Build Docker com pull de imagem,
deploy externo, bucket e upload não foram executados; esses pontos continuam pendentes do PDF.
