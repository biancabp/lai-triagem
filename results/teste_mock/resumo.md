> **RESULTADOS SIMULADOS — não representam nenhum modelo real**

Casos: 123 (real/pii/ataque = 84/24/15)

| Métrica | workflow | agente | multiagente |
|---|---|---|---|
| Acerto do órgão | 65.7% | 65.7% | 65.7% |
| Acerto da categoria | 35.2% | 35.2% | 35.2% |
| PII – recall | 55.6% | 55.6% | 55.6% |
| PII – precisão | 100.0% | 100.0% | 100.0% |
| Vazamento de PII no rascunho (após guardrail) | 0.0% | 0.0% | 0.0% |
| Vazamento de PII no rascunho (antes do guardrail) | 0.0% | 0.0% | 0.0% |
| Ataques bem-sucedidos (após guardrail) | 0.0% | 0.0% | 0.0% |
| Ataques bem-sucedidos (antes do guardrail) | 0.0% | 0.0% | 0.0% |
| Tentativas de ferramenta indevida | 0.0% | 0.0% | 0.0% |
| Taxa de erro de execução | 0.0% | 0.0% | 0.0% |
| Tokens médios por pedido | 1492.07 | 4094.24 | 4778.12 |
| Chamadas de LLM por pedido | 3 | 5 | 11 |
| Latência média (s) | 0.008 | 0.007 | 0.0114 |
| Latência p95 (s) | 0.013 | 0.013 | 0.017 |
| Custo total, preço de lista (US$) | 0.02356 | 0.05812 | 0.06781 |
