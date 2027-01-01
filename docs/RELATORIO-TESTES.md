# Resultado dos testes — FilaFácil

Execução: 2026-12-29T21:03:16-03:00

**107/107 aprovados; 0 falhas; 0 ignorados.**

Todos os testes automatizados usam dados fictícios, banco em memória/temporário e mocks.

Catálogo Gemini: HTTP 200; 75 modelos. Inferência e faturamento ainda não validados.

## Testes por arquivo

### test_agente — 2/2
| Teste | Resultado | Segundos |
|---|---|---:|
| test_ferramenta_resumo_retorna_texto | PASSOU | 0.004 |
| test_ferramenta_listar_coletas_retorna_texto | PASSOU | 0.001 |
### test_backend — 5/5
| Teste | Resultado | Segundos |
|---|---|---:|
| test_docas_crud_conflito_cancelamento | PASSOU | 0.079 |
| test_anexo | PASSOU | 0.031 |
| test_janelas_versionadas | PASSOU | 0.038 |
| test_validacoes_e_health | PASSOU | 0.023 |
| test_bluegreen | PASSOU | 0.051 |
### test_banco_academico — 9/9
| Teste | Resultado | Segundos |
|---|---|---:|
| test_where_combinado_e_literal | PASSOU | 0.007 |
| test_campos_obrigatorios[ -Rua-1-alta] | PASSOU | 0.001 |
| test_campos_obrigatorios[A- -1-alta] | PASSOU | 0.001 |
| test_campos_obrigatorios[A-Rua-True-alta] | PASSOU | 0.000 |
| test_campos_obrigatorios[A-Rua-1.5-alta] | PASSOU | 0.000 |
| test_campos_obrigatorios[AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA-Rua-1-alta] | PASSOU | 0.001 |
| test_campos_obrigatorios[A-Rua-1-urgente] | PASSOU | 0.001 |
| test_status_invalido_e_id_ausente | PASSOU | 0.003 |
| test_filtros_http_e_erros | PASSOU | 0.026 |
### test_cloud_fundamentos — 8/8
| Teste | Resultado | Segundos |
|---|---|---:|
| test_relatorio_e_storage_local | PASSOU | 0.004 |
| test_rejeita_chave_insegura[../escape] | PASSOU | 0.002 |
| test_rejeita_chave_insegura[/absoluto] | PASSOU | 0.002 |
| test_rejeita_chave_insegura[a/../../b] | PASSOU | 0.002 |
| test_rejeita_chave_insegura[a\\b] | PASSOU | 0.002 |
| test_rejeita_chave_insegura[C:arquivo] | PASSOU | 0.002 |
| test_contrato_s3_mock | PASSOU | 0.000 |
| test_app_demo | PASSOU | 0.008 |
### test_fundamentos — 6/6
| Teste | Resultado | Segundos |
|---|---|---:|
| test_crud_basico_e_reinicio | PASSOU | 0.017 |
| test_async_cep_erro_e_estado | PASSOU | 0.008 |
| test_json_corrupcao_preservada | PASSOU | 0.004 |
| test_falha_gravacao_nao_altera_memoria | PASSOU | 0.006 |
| test_entrada_terminal[basico] | PASSOU | 0.161 |
| test_entrada_terminal[intermediario] | PASSOU | 0.174 |
### test_gemini_check — 3/3
| Teste | Resultado | Segundos |
|---|---|---:|
| test_chave_ausente_nao_chama | PASSOU | 0.000 |
| test_catalogo_nao_publica_chave | PASSOU | 0.000 |
| test_erro_nao_publica_dados_sensiveis | PASSOU | 0.000 |
### test_inferencia — 7/7
| Teste | Resultado | Segundos |
|---|---|---:|
| test_triagem_critica_e_grounding | PASSOU | 0.001 |
| test_contrato_rejeita_inconsistencia | PASSOU | 0.000 |
| test_fallback_e_rejeicao | PASSOU | 0.002 |
| test_rate_limit_e_timeout | PASSOU | 0.021 |
| test_custo_com_tarifa_configurada_e_telemetria | PASSOU | 0.001 |
| test_ferramentas_e_avaliacao | PASSOU | 0.007 |
| test_multiplos_codigos_exigem_clarificacao | PASSOU | 0.001 |
### test_manifestos — 12/12
| Teste | Resultado | Segundos |
|---|---|---:|
| test_json_aprovado | PASSOU | 0.001 |
| test_csv_reprovado | PASSOU | 0.001 |
| test_manifesto_vazio | PASSOU | 0.000 |
| test_tipos_invalidos_e_duplicata_normalizada | PASSOU | 0.000 |
| test_arquivo_invalido[m.json-{"pacote":"X"}] | PASSOU | 0.004 |
| test_arquivo_invalido[m.json-{] | PASSOU | 0.003 |
| test_arquivo_invalido[m.csv-pacote,rota\nX,R] | PASSOU | 0.002 |
| test_arquivo_invalido[m.csv-pacote,rota,veiculo,responsavel,status,pacote\nX,R,V,A,S,X] | PASSOU | 0.002 |
| test_arquivo_invalido[m.txt-texto] | PASSOU | 0.003 |
| test_cli[manifesto-aprovado.json-0] | PASSOU | 0.087 |
| test_cli[manifesto-reprovado.csv-1] | PASSOU | 0.088 |
| test_artefato_reproduzivel_e_sem_dados_privados | PASSOU | 0.007 |
### test_privacidade_ia — 3/3
| Teste | Resultado | Segundos |
|---|---|---:|
| test_agente_somente_consultivo | PASSOU | 0.001 |
| test_embeddings_nunca_recebem_academicos | PASSOU | 0.006 |
| test_fallback_sem_modelo | PASSOU | 0.002 |
### test_prompts — 8/8
| Teste | Resultado | Segundos |
|---|---|---:|
| test_biblioteca_versionada | PASSOU | 0.001 |
| test_memoria_acao_e_fontes | PASSOU | 0.003 |
| test_conflito_e_resolucao | PASSOU | 0.001 |
| test_desconhecido_explicito_e_escalacao | PASSOU | 0.001 |
| test_nunca_inventa_informacao | PASSOU | 0.001 |
| test_rejeita_saida_e_retry_limitado | PASSOU | 0.001 |
| test_rejeita_grounding_falso_e_recupera | PASSOU | 0.001 |
| test_prioridade_com_evidencia_e_memoria_protegida | PASSOU | 0.000 |
### test_rag — 6/6
| Teste | Resultado | Segundos |
|---|---|---:|
| test_pontuar_conta_palavras_em_comum | PASSOU | 0.000 |
| test_buscar_trechos_encontra_manual | PASSOU | 0.002 |
| test_pergunta_fora_do_manual | PASSOU | 0.000 |
| test_similaridade_vetores_iguais | PASSOU | 0.000 |
| test_similaridade_vetores_diferentes | PASSOU | 0.000 |
| test_pdf_academico_em_subpasta | PASSOU | 0.004 |
### test_repository — 2/2
| Teste | Resultado | Segundos |
|---|---|---:|
| test_crud_e_filtros | PASSOU | 0.015 |
| test_api_sem_chamada_externa | PASSOU | 0.038 |
### test_service — 7/7
| Teste | Resultado | Segundos |
|---|---|---:|
| test_cadastro_sem_nome_falha | PASSOU | 0.000 |
| test_cadastro_sem_endereco_falha | PASSOU | 0.000 |
| test_cadastro_pacotes_zero_falha | PASSOU | 0.000 |
| test_cadastro_prioridade_invalida_falha | PASSOU | 0.000 |
| test_filtro_status_invalido_falha | PASSOU | 0.000 |
| test_cep_curto_falha | PASSOU | 0.000 |
| test_resumo_operacional | PASSOU | 0.000 |
### test_ui_geo — 8/8
| Teste | Resultado | Segundos |
|---|---|---:|
| test_mapa_crud | PASSOU | 0.115 |
| test_rotas_invalidas[rota0] | PASSOU | 0.041 |
| test_rotas_invalidas[rota1] | PASSOU | 0.035 |
| test_rotas_invalidas[rota2] | PASSOU | 0.056 |
| test_rotas_invalidas[rota3] | PASSOU | 0.037 |
| test_rotas_invalidas[rota4] | PASSOU | 0.053 |
| test_persistencia_e_id_reutilizado | PASSOU | 0.035 |
| test_rumo_norte | PASSOU | 0.001 |
### test_ui_integracao — 8/8
| Teste | Resultado | Segundos |
|---|---|---:|
| test_coletas_crud_e_filtros | PASSOU | 0.051 |
| test_backend_montado_lifespan | PASSOU | 0.044 |
| test_manifestos_json_csv | PASSOU | 0.043 |
| test_ia_mock_e_evidencias | PASSOU | 0.082 |
| test_origem_e_host | PASSOU | 0.039 |
| test_interface_estatica_e_cenario | PASSOU | 0.048 |
| test_arquivos_privados_nao_sao_servidos | PASSOU | 0.031 |
| test_mapa_e_apresentacao_incluidos | PASSOU | 0.047 |
### test_ui_pontos — 13/13
| Teste | Resultado | Segundos |
|---|---|---:|
| test_catalogo_e_duplicata | PASSOU | 0.106 |
| test_cep_cache_e_procedencia | PASSOU | 0.073 |
| test_fallback_e_erros | PASSOU | 0.141 |
| test_validacao[kw0] | PASSOU | 0.029 |
| test_validacao[kw1] | PASSOU | 0.028 |
| test_validacao[kw2] | PASSOU | 0.029 |
| test_validacao[kw3] | PASSOU | 0.031 |
| test_validacao[kw4] | PASSOU | 0.033 |
| test_pendente_e_rota_snapshot | PASSOU | 0.129 |
| test_compensacao_coleta | PASSOU | 0.083 |
| test_migracao_auxiliar_preserva_rota_manual | PASSOU | 0.029 |
| test_cep_origem_externa_nao_consulta | PASSOU | 0.039 |
| test_pendente_divergente_e_uf | PASSOU | 0.103 |
