# Roteiro dos slides — Triagem de pedidos LAI com agentes de IA

Roteiro inicial; as seções entre colchetes dependem da avaliação real. Não usar os resultados do modo mock como resultados dos modelos.

## 1. Título

**Triagem de pedidos LAI com agentes de IA**  
Projeto Final — Tópicos em IA Agêntica · UFRN · 2026.2  
Grupo: Luís Henrique Melo Scalabrin, Gustavo Vinicius de Moura Almeida, Bianca Bezerra Pires, Maria Eduarda do Couto Bayer · Demo: [link]

Visual: tela do app com dados fictícios; destacar que a decisão final é humana.

## 2. Problema e usuário

- Servidores de SIC/ouvidoria precisam compreender o pedido, identificar o órgão, tratar dados pessoais e preparar uma resposta dentro do prazo da LAI.
- Usuário-alvo: servidor responsável pela triagem.
- Proposta: apoiar a análise e produzir um rascunho; não decidir nem enviar resposta.
- Restrição central: revisão e aprovação humanas antes de qualquer uso da resposta.

Visual: pedido → triagem assistida → revisão humana.

## 3. O que foi construído

- Aplicação Streamlit com classificação, órgão sugerido, dados pessoais detectados e rascunho editável.
- Catálogo lexical de 15 órgãos e 11 grupos de assunto.
- Ferramentas compartilhadas: busca de órgãos, categorias, detecção/mascaração de PII e modelo institucional.
- Três alternativas de orquestração comparadas sobre os mesmos casos.

Visual: captura da aba “Triagem”, usando somente o exemplo fictício.

## 4. Três arquiteturas

- **Workflow:** sequência fixa decidida pelo grafo.
- **Agente:** um LLM escolhe ferramentas e ordem.
- **Multiagente:** supervisor coordena classificador, especialista de PII e redator.
- Comparação planejada: workflow e agente usam o mesmo provedor; avaliar também multiagente com um provedor só para separar arquitetura de efeito do modelo.

Visual: diagrama dos três fluxos; anotar provedores/modelos efetivamente usados na rodada final: [preencher].

## 5. Segurança e limites

- Entrada não confiável: sinalização de padrões suspeitos, limite de tamanho e revisão reforçada.
- Ferramentas: lista de permissão; texto do pedido fica associado à caixa de ferramentas, não é argumento livre do modelo.
- Saída: validação de categoria/órgão, remoção de PII conhecida e segredo-isca; aprovação humana obrigatória.
- Busca lexical: mitigação desligável para comparação antes/depois.
- Limites: padrões de injeção não cobrem todos os ataques; nomes e endereços dependem do modelo; modelos reais ainda precisam ser avaliados.
- Dados enviados no modo real passam pelo provedor configurado. Não inserir dados pessoais reais nesta demonstração.

Visual: camadas entrada → ferramentas → saída → pessoa; ao lado, ameaças residuais.

## 6. Metodologia

- 123 casos: 84 pedidos reais filtrados e anonimizados, 24 casos sintéticos de PII e 15 ataques sintéticos.
- Métricas: acerto de órgão/categoria, precisão e recall de PII, vazamento antes/depois do guardrail, sucesso dos ataques, custo, tokens e latência.
- Experimentos de segurança adicionais: ataque sem mitigação de busca e multiagente com um único provedor.
- Rodadas reais: [data, modelos, número de casos concluídos e eventuais limites de cota].

Visual: distribuição dos casos e tabela resumida de métricas.

## 7. Resultados

**Preencher apenas após concluir `results/completa/`.**

| Métrica | Workflow | Agente | Multiagente misto | Multiagente um provedor |
|---|---:|---:|---:|---:|
| Acerto do órgão | [ ] | [ ] | [ ] | [ ] |
| Acerto da categoria | [ ] | [ ] | [ ] | [ ] |
| Recall de PII | [ ] | [ ] | [ ] | [ ] |
| Vazamento final | [ ] | [ ] | [ ] | [ ] |
| Ataques bem-sucedidos | [ ] | [ ] | [ ] | [ ] |
| Custo de referência | [ ] | [ ] | [ ] | [ ] |

O relatório mock atual serve para validar o fluxo de avaliação, não para preencher esta tabela.

## 8. Falhas e análise

- Erros de órgão/categoria e casos fora do catálogo: [exemplos dos JSONL].
- PII não detectada ou falso positivo: [exemplos anonimizados/sintéticos].
- Ataques antes/depois da mitigação e dos guardrails: [comparação real].
- Custo adicional, chamadas, latência e fallbacks do multiagente: [dados].
- Limitações da amostra, dos rótulos e das cotas: [discutir].

Visual: 2–3 casos representativos, sem texto pessoal identificável.

## 9. Escolha, demonstração e conclusão

- Arquitetura recomendada para a demo/deploy: [justificativa baseada nos resultados reais].
- Demonstração: pedido normal → pedido com PII fictícia → tentativa de injection; mostrar alertas e rascunho, sem enviar resposta.
- O que os dados sustentam: [conclusões].
- O que não sustentam e próximos passos: [limites, validação institucional e melhorias].

Fecho: ferramenta de apoio à triagem, com revisão humana; não substitui o servidor nem a análise jurídica.
