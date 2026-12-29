# FilaFácil Logística
- Trabalhe somente neste repositório, sem cópias de projeto.
- Leia docs/00-ESTRUTURA-E-REQUISITOS.md antes de implementar uma etapa.
- Preserve os PDFs originais e o histórico Git; não versionar .env, banco, PDFs do curso ou dados pessoais.
- Controller -> services -> persistence; isole ViaCEP e IA nos módulos próprios.
- Preserve python main.py e uvicorn api:app; mantenha mudanças incrementais.
- Antes de concluir, execute python -m pytest -q. Testes usam banco em memória, dados fictícios e mocks; não chamar provedores externos.
- Não misture enunciados acadêmicos com regras operacionais. Implemente funcionalidades só conforme a etapa autorizada; nada de deploy, push ou ações reais sem autorização.

- Comente em português os passos relevantes, explicando por que a regra existe, não apenas o que a linha faz.
- Ao concluir cada etapa, atualize docs/progresso.json com evidência e limitações; execute python -m filafacil.progresso --testar para regenerar o painel.
