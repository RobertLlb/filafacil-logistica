# Interface operacional FilaFácil

## Como abrir
Clique duas vezes em Abrir FilaFacil.cmd na raiz do projeto ou execute:
    python -m filafacil interface
O inicializador verifica a porta 41876, reaproveita uma instância saudável
e abre http://127.0.0.1:41876/ no navegador. Somente loopback local; não há
exposição pública, LAN, túnel ou cobrança de cloud.

## Funções
- Visão geral: indicadores reais do banco, situação de coletas e próximos agendamentos.
- Pátio 3D e mapa: cena geométrica em perspectiva, órbita/zoom, oito docas D01–D08;
  selecione uma doca na maquete ou no mapa para ver agendamentos de hoje. Caminhões
  representam docas em descarga. Layout ilustrativo, não GPS; docas sem nome reconhecido
  não recebem localização inventada.
- Coletas: cadastro, filtros combináveis, atualização explícita de status e exclusão
  confirmada pelo operador. Endereço inserido manualmente, sem consulta externa.
- Docas: agendamento, horários, conflitos, atualização, cancelamento e anexo local até 1 MiB.
- Janelas: CRUD, lotação/capacidade, versões API v1 e v2.
- Manifestos: JSON/CSV, exemplo fictício, relatório e exportação.
- IA: modo simulado por padrão, triagem e prompts com contexto incremental;
  conexão de catálogo Gemini demonstrada separadamente, sem geração real.
- Projeto: painel, relatório detalhado, estado dos dez módulos e comandos.

## Arquitetura e segurança
A fachada filafacil/ui/app.py reúne os serviços existentes e o backend de docas
e janelas, sem duplicar banco de coletas ou regras. O banco separado do backend
é criado quando necessário; a base original permanece na raiz. A interface não
gera exemplos nos bancos reais. As mutações acontecem apenas por ação do operador.
A documentação está acessível somente por localhost. Não compartilhar a porta
por rede sem autorização e revisão de segurança.

## QA
Servidor e navegador Chrome headless de teste foram executados com SQLite
temporários e dados fictícios: 4 coletas, 30 pacotes, 3 agendamentos; os indicadores,
a maquete e o mapa mostraram os estados. Todos os recursos estáticos, API e DOM
responderam corretamente; SHA-256 do banco original preservado. A cena é uma
projeção de geometria 3D em Canvas 2D, sem motor externo ou CDN.

## Mapa geográfico e rotas (atualização)

A página Mapa e rotas integra cada coleta a uma origem e a um destino, marcados
manualmente com cliques ou coordenadas. A distância e o rumo inicial usam a fórmula
Haversine/azimute. A seta é uma indicação em linha reta, não uma rota de estrada
ou monitoramento GPS de veículo. Cada rota persiste em filafacil-rotas.db, vinculado
ao ID e data de criação da coleta sem alterar o esquema original. Coletas antigas
sem pontos aparecem em uma lista de pendências; não são geocodificadas automaticamente.
Ao criar coleta, a interface abre o formulário de rota e exige pontos para avançar
às situações em coleta ou coletada pela tela.

O mapa offline usa 27 limites estaduais públicos do IBGE (API de malhas, qualidade
intermediária), data 29/12/2026, SHA-256 09bc90c2391229ed1b07f11bbde0986180139f64b5e882379d8926c21eff0052.
Fonte: https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&qualidade=intermediaria&intrarregiao=UF
Para visualizar ruas, ative conscientemente Mapa de ruas OSM. Somente tiles do
campo de visão são solicitados; nenhuma geocodificação ou envio de endereço/rota.
A atribuição e política OSM permanecem visíveis. Sem pré-download de mosaicos.

A IA mostra cartões, resumo, tipo, prioridade, ação, revisão humana, fontes,
campos faltantes e rubrica; detalhes técnicos somente recolhíveis, sem JSON bruto.
QA interativa em navegador separado com banco temporário: duas coletas fictícias,
rota salva por formulário, origem/destino/seta e consulta real do IBGE local
renderizados; triagem e prompts mock mostrados sem bloco pre de JSON bruto.
94 testes automatizados aprovados. Não houve tráfego de tiles em testes automatizados.

## Cadastro reutilizável de pontos logísticos

1. Abra Cadastro de pontos. Informe nome, tipo (coleta, entrega, ambos ou base) e CEP.
2. Clique Consultar CEP: somente o código postal é consultado na BrasilAPI v2,
   com fallback ViaCEP. Logradouro/cidade/UF são preenchidos, e coordenadas do CEP
   podem ser sugeridas. Não são automaticamente a posição exata da empresa.
3. Informe número/complemento, confira a posição e confirme a coordenada.
   Pode salvar pendente; para reutilização a rota exige CEP validado,
   ponto ativo e posição confirmada. O servidor rejeita CEP divergente, duplicatas,
   incompatibilidade de tipo, coordenadas fora do envelope da UF e origem igual ao destino.
4. Em Coletas selecione dois pontos existentes. A coleta e sua rota são criadas
   automaticamente; a rota salva IDs do catálogo e snapshot dos endereços/coords,
   sem alterar a base original nem a rota histórica ao editar o ponto.
5. Em Mapa e rotas selecione uma coleta existente e aplique os pontos cadastrados.
   Pontos confirmados ficam marcados no mapa; manuais/pendentes são separados.
6. Em Pátio 3D selecione um ponto tipo base para associar a instalação ao endereço
   real; a maquete continua ilustrativa. A localização abre no mapa geográfico.
7. Desative pontos em vez de apagar, preservando rastreabilidade.

Fontes: https://brasilapi.com.br/docs#tag/CEP-V2 ; https://viacep.com.br/ ;
malha IBGE local. A coordenada sugerida pelo CEP é aproximada; a validação
não comprova entrada exata, propriedade ou GPS em tempo real. Distância e seta
continuam em linha reta; roteamento viário não implementado nesta etapa.

QA: consulta real de CEP público 01001-000 retornou Praça da Sé, São Paulo/SP
e coordenadas aproximadas; nenhum CEP de cliente foi enviado durante a validação.
Navegador headless isolado: três pontos fictícios cadastrados e validados com
respostas mock, criação automática de coleta/rota a partir de IDs, seleção de base
e endereço. 107 testes offline aprovados; nenhum novo registro fictício na base real.
