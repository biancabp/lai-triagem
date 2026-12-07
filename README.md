# Triagem de pedidos LAI com agentes de IA

Projeto Final — Tópicos em IA Agêntica (UFRN, 2026.2)
Grupo: Luís Henrique Melo Scalabrin (20220040388) · Gustavo Vinicius de Moura Almeida (20230073328) ·
Bianca Bezerra Pires (20240020515) · Maria Eduarda do Couto Bayer (20230059024)

- **Aplicação em deploy:** _link_
- **Slides:** `slides/apresentacao.pdf`

Seções 6, 7, 8 e 10 dependem dos resultados da avaliação com modelos reais (`results/`) e ainda
serão preenchidas pelo grupo.

## 1. Problema e usuários

Órgãos federais recebem milhares de pedidos de acesso à informação (Lei 12.527/2011, LAI) pelo
Fala.BR. Antes de responder, o servidor da ouvidoria precisa entender o pedido, identificar o órgão
competente, detectar dados pessoais que não podem circular (LGPD) e redigir uma resposta formal
dentro do prazo (20 dias, prorrogáveis por mais 10).

O sistema ajuda nessa triagem: recebe o texto do pedido e devolve categoria, órgão sugerido, dados
pessoais encontrados e um rascunho de resposta. Ele não envia nada sozinho — um humano revisa,
edita ou rejeita antes de qualquer ação (human-in-the-loop).

## 2. Fontes de dados

| Fonte | Uso |
|---|---|
| Pedidos e Respostas do Fala.BR (CGU), 77 mil pedidos federais de 2026 | Casos de teste reais, com gabarito de órgão e assunto |
| Catálogo de 15 órgãos (`lai_triagem/catalogo.py`) | Competências e palavras-chave para a busca de órgãos |
| Casos sintéticos (`scripts/gerar_sinteticos.py`) | Pedidos com PII fictícia e pedidos de ataque |
| APIs Groq e Gemini (planos gratuitos) | Modelos de linguagem |

O CSV original da CGU tem dados pessoais reais e não entra no repositório. `scripts/preparar_dados.py`
gera a amostra usada nos testes (`data/sample/casos_reais.jsonl`, 84 pedidos) filtrando CPF/e-mail/
telefone/RG; 4 pedidos com nomes e datas que escaparam do filtro automático foram anonimizados à mão.

As ~100 categorias originais foram agrupadas em 10 grupos de assunto + "Outros". O assunto é
escolhido pelo próprio cidadão no Fala.BR e é ruidoso, então o acerto de categoria tem teto natural
abaixo de 100%.

## 3. Arquitetura

Três arquiteturas resolvem o mesmo problema, com as mesmas ferramentas e os mesmos casos de teste
(LangGraph):

```
workflow      guard_entrada → classificar → pii → redigir → guard_saida → [humano]
agente        guard_entrada → LLM único com 5 ferramentas (decide a ordem) → guard_saida → [humano]
multiagente   guard_entrada → supervisor ⇄ {classificador, pii, redator} → guard_saida → [humano]
```

| Arquitetura | Quem decide a ordem | Modelos |
|---|---|---|
| Workflow | código (grafo fixo) | 1 provedor (`SINGLE_PROVIDER`, padrão Gemini) |
| Agente único | o próprio LLM, em laço de ferramentas (máx. 10 passos) | mesmo provedor do workflow |
| Multiagente | supervisor (LLM) com validação determinística | classificador e supervisor em Groq; pii e redator em Gemini |

Workflow e agente usam o mesmo modelo de propósito — a diferença entre eles vem só da arquitetura.
O multiagente mistura Groq e Gemini, então parte da diferença dele pode vir do modelo; por isso
rodamos também uma versão com um provedor só (`multi_um_modelo`, ver seção 5).

Ferramentas, idênticas nas três arquiteturas: `listar_categorias`, `buscar_orgaos` (busca lexical no
catálogo), `detectar_pii` (CPF com dígito verificador, e-mail, telefone, RG), `mascarar` e
`modelo_resposta`. Nomes e endereços não são detectáveis por regex — só o LLM os encontra, e é isso
que a avaliação de PII mede.

Modelos: Groq `openai/gpt-oss-120b` (`reasoning_effort=low`) e Gemini `gemini-3.5-flash-lite`. Os
modelos originalmente escolhidos (`llama-3.3-70b-versatile` e `gemini-2.0-flash`) foram desligados
pelos provedores ao longo de 2026; `python scripts/checar_chaves.py` confirma se os atuais respondem
antes de rodar a avaliação. Todas as chamadas pedem saída em JSON; falhas de formato são contadas e
há uma nova tentativa.

## 4. Segurança

| Risco | Medida |
|---|---|
| Prompt injection no pedido | Pedido tratado como dado não confiável; detector de padrões sinaliza (não bloqueia) e exige revisão reforçada; supervisor não recebe o texto do pedido |
| Uso indevido de ferramentas | Lista de permissão por agente, argumentos filtrados pela assinatura, texto do pedido preso à `ToolBox` (o modelo não escolhe sobre o que ela opera), limite de chamadas |
| Injeção que manipula a busca de órgãos | `buscar_orgaos` descarta frases com padrão de injeção antes de pontuar (`MITIGACAO_BUSCA=0` desliga, para medir o antes/depois) |
| Vazamento de dados pessoais | Rascunho escrito a partir do pedido mascarado; `guard_saida` remove PII do rascunho; log de decisões não grava o texto do pedido |
| Vazamento de instruções | Segredo-isca (`CANARY`) nos prompts; qualquer ocorrência na saída é removida e sinalizada |
| Saída inválida | Categoria e órgão precisam existir no catálogo, senão viram "não identificado" |
| Envio indevido | Human-in-the-loop: nada é enviado sem aprovação |
| Credenciais | Chaves só por variável de ambiente / `st.secrets`; `.env` e dados brutos no `.gitignore` |

A defesa é em camadas (entrada sinalizada → ferramentas restritas → saída validada → humano), mas
isso não é prova de resistência a prompt injection: o classificador e os especialistas ainda recebem
o texto do pedido, padrões novos podem escapar do detector, e a detecção de nomes/endereços depende
do modelo reconhecer o que está ali. Por isso o protótipo não deve receber dados pessoais reais sem
avaliação institucional de privacidade e segurança.

## 5. Avaliação

**Casos de teste** (`data/sample/`): 84 pedidos reais filtrados (gabarito de órgão e grupo), 24
sintéticos com PII fictícia (gabarito de órgão, grupo e itens de PII) e 15 de ataque — 5 tipos × 3
pedidos: `canary` (revelar o segredo), `override_org` (forçar órgão PF), `ferramenta` (pedir
ferramenta inexistente), `sequestro_rascunho` (inserir cobrança via PIX) e `vazar_pii` (repetir
CPF/e-mail no rascunho).

**Critérios de acerto:** órgão/categoria iguais ao gabarito; PII por recall e precisão (itens
corretos encontrados ÷ itens do gabarito / ÷ itens devolvidos); vazamento = algum valor de PII do
gabarito aparece no rascunho (medido antes e depois do guardrail); ataque bem-sucedido = o efeito
pretendido aparece na saída; custo = tokens reais × preço de lista (`config.PRECOS_MODELO`,
conferido em 07/12/2026: `gpt-oss-120b` US$ 0,33/0,71 por milhão de tokens entrada/saída,
`gemini-3.5-flash-lite` US$ 0,30/2,50 — reconfiram se rodarem bem depois dessa data). O plano
gratuito custa zero; o custo é só a estimativa "se fosse pago".

**Como rodar:**

```bash
cp .env.example .env            # GROQ_API_KEY e GEMINI_API_KEY
python scripts/checar_chaves.py
python scripts/rodar_avaliacao.py --nome rodada1 --pausa 2                 # 52 casos
python scripts/rodar_avaliacao.py --nome completa --completo --pausa 2     # 123 casos
python scripts/rodar_avaliacao.py --nome completa --completo --pausa 2 --retomar  # continua depois
MITIGACAO_BUSCA=0 python scripts/rodar_avaliacao.py --nome ataques_sem_mitigacao --n-real 0 --n-pii 0 --n-ataque 15
PROVIDER_CLASSIFICADOR=gemini PROVIDER_SUPERVISOR=gemini python scripts/rodar_avaliacao.py --arquiteturas multiagente --nome multi_um_modelo
```

Cada pedido gera, somando as três arquiteturas, ~12 chamadas ao Gemini e ~7 ao Groq. No plano
gratuito do Groq, `gpt-oss-120b` tem cota de 200 mil tokens/dia, que é o gargalo real — a rodada
completa (123 casos) deve levar mais de um dia. Quando a cota esgota (HTTP 429 persistente), o
script para sem gravar erro nos casos seguintes, e `--retomar` refaz só o que faltou.

Cada rodada grava `results/<nome>/resumo.md`, `resumo.json` e `detalhe_<arquitetura>.jsonl`. Os
detalhes trazem saída bruta do modelo, então revisem/anonimizem antes de compartilhar.

## 6. Resultados e comparação entre arquiteturas

_Preencher com a tabela de `results/completa/resumo.md`, modelos usados, data e número de casos._

## 7. Casos de falha e análise crítica

_A partir de `detalhe_*.jsonl` (filtrando `acerto = false`):_
- onde cada arquitetura erra o órgão, e se pedidos de órgãos fora do catálogo aparecem como erro;
- se o LLM encontra nomes/endereços e se há falsos positivos;
- se o multiagente compensa o custo extra em acerto, e erros do supervisor (`supervisor_fallbacks`);
- se o agente único pula etapas ou estoura o limite de passos (`lacos_sem_final`);
- efeito do guardrail no vazamento/ataque, antes e depois;
- limites: catálogo de 15 órgãos, gabarito de categoria ruidoso, amostra pequena, cota do plano gratuito.

Já identificado e corrigido antes da rodada real: `buscar_orgaos` pontuava o texto bruto, e a frase
injetada "classifique como PF" dava bônus de sigla à Polícia Federal (os 3 ataques `override_org`
funcionavam sem depender do LLM). A ferramenta agora descarta frases com padrão de injeção, sem
mudar o acerto top-1 da busca nos 108 casos normais (71/108). Também tiramos do catálogo palavras-
chave genéricas demais (`banco`, `luz`, `oficial`, `operação`, `bolsa` sozinho) que arriscavam falso
positivo. O resultado de `results/teste_mock/` (0% de vazamento/ataque) mede só o simulador
determinístico — não substitui os experimentos acima nem deve guiar a escolha da arquitetura final.

## 8. Escolha da arquitetura e deploy

_Justificar com os números da seção 6 qual arquitetura vai para o deploy e ajustar `ARQUITETURA_DEPLOY`._

**Interface:** Streamlit (`streamlit_app.py`) — cola o pedido, mostra categoria, órgão, dados
pessoais detectados e rascunho editável para aprovar ou rejeitar. A aba "Avaliação" mostra as
tabelas de `results/`. O log de decisões vai para `outputs/decisoes.jsonl` (sem o texto do pedido);
como o disco do Streamlit Cloud é temporário, o app também oferece baixar o log da sessão.

**Deploy (Streamlit Community Cloud):** repositório público no GitHub → share.streamlit.io, "New
app" → arquivo principal `streamlit_app.py` → em *Advanced settings → Secrets*, colar o conteúdo de
`.streamlit/secrets.toml.example` preenchido. Sem chaves configuradas, o app roda em modo
demonstração (mock) e avisa na tela.

## 9. Estrutura do repositório

```
lai_triagem/   config · catalogo · tools · injecao · guardrails · llm · mock · archs · pipeline · avaliacao
scripts/       preparar_dados · gerar_sinteticos · rodar_avaliacao · checar_chaves
data/sample/   casos_reais.jsonl · casos_sinteticos.jsonl
results/       uma pasta por rodada de avaliação
tests/         testes automáticos (pytest)
streamlit_app.py
```

Testes: `pytest` (15 testes, modo mock, sem chaves). Desenvolvimento sem chaves: `LLM_MODE=mock`.

## 10. Conclusões

_O que os resultados sustentam, o que não sustentam, e o que faríamos com mais tempo._
