# Verificação Gemini
A credencial local está configurada; a consulta ao catálogo oficial retornou HTTP 200
e 75 modelos (403 ms). Gemini 2.5 Flash e Gemini Embedding 001 aparecem no catálogo.
O catálogo não garante permissão para gerar, cota, disponibilidade ou preço efetivo.

- Diagnóstico somente metadados: python -m filafacil.ai.gemini_check
- Avaliação simulada: python -m filafacil.ai.inferencia --avaliar
- Relatório completo: python -m filafacil.relatorio_testes
- O adaptador ProvedorGemini existe, mas a inferência real precisa de autorização explícita e confirmação do nível gratuito.
- Nunca enviar dados reais ou PDFs à avaliação. Não imprimir ou versionar a chave.
Fontes: https://ai.google.dev/api/models e https://ai.google.dev/gemini-api/docs/pricing.
