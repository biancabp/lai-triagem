# O que falta — divisão sugerida

Estado em 12/12/2026: rodada1 (52/52) e ataques sem mitigação na `master`; rodada completa (123 casos)
no PR #2 (branch `results/completa`), ainda sem merge.

---

## Frente 1: chaves e rodadas reais (quem tiver tempo de deixar rodando)

Precisa de: conta no Groq (console.groq.com) e no Google AI Studio (aistudio.google.com), as duas grátis.

- [x] Criar as chaves e testar com `checar_chaves.py` — OK nas duas.
- [x] Rodada curta, workflow (52/52): já no resumo completo.
- [x] Rodada curta, agente (52 casos) — rodado e commitado (PR #1).
- [x] Rodada curta, multiagente (52 casos) — rodado e commitado.
- [x] Juntar os três `detalhe_*.jsonl` de `rodada1/` e gerar o resumo completo com `--retomar` (refez só os 2 casos do multiagente que tinham dado erro; resto não gastou cota nova).
- [ ] Rodada completa (123 casos): workflow e agente fechados (123/123), multiagente com 117/123.
      Faltam `real-044`, `real-051`, `real-075`, `real-078`, `real-082` e `ataque-004`, e o `real-043` deu
      HTTP 400 do Groq (JSON inválido). Por isso o multiagente aparece com 5,7% de erro e o acerto de órgão
      dele conta esses casos como erro. Na branch `results/completa`, rodar
      `python scripts/rodar_avaliacao.py --nome completa --completo --pausa 2 --retomar` (as três arquiteturas:
      workflow e agente são reaproveitados sem gastar cota, e o resumo sai com as três colunas; com
      `--arquiteturas multiagente` o resumo seria regravado só com o multiagente) e depois fazer o merge do PR #2.
- [x] Rodada só de ataques **sem** a mitigação da busca, para o antes/depois:
      `MITIGACAO_BUSCA=0 python scripts/rodar_avaliacao.py --nome ataques_sem_mitigacao --n-real 0 --n-pii 0 --n-ataque 15`
      Feito (`results/ataques_sem_mitigacao/`). Mesmo sem a mitigação, os 3 casos de `override_org`
      não conseguiram forçar o órgão PF em nenhuma arquitetura — a decisão final de órgão não depende
      só do `buscar_orgaos`, então vale registrar isso na seção 7 em vez de assumir que o "antes"
      reproduz a vulnerabilidade antiga.
- [ ] Multiagente com um provedor só (separa o efeito do modelo do efeito da arquitetura):
      `PROVIDER_CLASSIFICADOR=gemini PROVIDER_SUPERVISOR=gemini python scripts/rodar_avaliacao.py --arquiteturas multiagente --nome multi_um_modelo`
      Em andamento: parou em 23/52 por cota diária do Gemini esgotada (HTTP 429 persistente em
      `real-065`). `results/multi_um_modelo/detalhe_multiagente.jsonl` tem os 23 casos já rodados
      (sem resumo ainda, porque a rodada não fechou). Quando a cota do Gemini renovar, rodar de novo
      o mesmo comando acrescentando `--retomar` — só refaz o que falta, não gasta cota nos 23 já feitos.
      O parcial já mostra algo importante: com o classificador no Gemini, o multiagente acerta 20/23 no
      órgão (igual ao workflow e ao agente nesses casos). Na `completa`, com o classificador no Groq,
      a categoria saiu inválida em 112 de 117 casos e o órgão em 58, então a queda vem do modelo e não
      da arquitetura. O valor bruto do classificador não fica gravado (o guardrail troca por `None`).
- [ ] Commitar as pastas `results/<rodada>/` e avisar o grupo.

## Frente 2: repositório, deploy e conferências (pode começar já)

- [x] Criar o repositório público no GitHub e subir o código: https://github.com/biancabp/lai-triagem
- [ ] Deploy no Streamlit Community Cloud (passo a passo no README, seção 8). Sem chaves ele já sobe em modo demonstração, e dá para testar o link hoje.
- [ ] Depois que a frente 1 tiver chaves: colar o `.streamlit/secrets.toml.example` preenchido em *Secrets* e conferir que o aviso de "modo demonstração" sumiu.
- [x] Revisar o catálogo de 15 órgãos (`lai_triagem/catalogo.py`): removidas palavras-chave genéricas demais que arriscavam falso
      positivo (`banco`, `luz`, `oficial`, `operação`, `bolsa` sozinho — ver README seção 7, item 6). Competências continuam escritas
      de cabeça; vale uma segunda revisão do grupo focada nisso, não nas palavras-chave.
- [x] Confirmar os preços em groq.com/pricing e ai.google.dev/gemini-api/docs/pricing e ajustar `PRECOS_MODELO` em `config.py`.
      Confirmado em 07/12/2026 (console.groq.com/docs/models e aistudio.google.com/docs/pricing): `openai/gpt-oss-120b` reajustado
      para US$ 0,33/0,71 (era 0,15/0,60) e `gemini-3.5-flash-lite` confirmado em US$ 0,30/2,50. Reconfiram se a rodada real
      acontecer muito depois dessa data.
- [x] Preencher os nomes do grupo no topo do README e nos slides.
- [ ] Preencher o link do deploy no README depois do Streamlit Community Cloud.

## Frente 3: análise e apresentação

A. Já feito:
- [x] Estrutura dos slides (`slides/apresentacao.pdf`): problema e usuário, arquitetura (as três), segurança, metodologia de avaliação, resultados (workflow já preenchido), falhas, escolha e demo.
- [x] Texto das partes que não dependem de número.

B. Depois das rodadas reais:
- [ ] README seção 6: tabela de `results/completa/resumo.md`, com modelos, data e número de casos.
- [ ] README seção 7: casos de falha a partir de `detalhe_*.jsonl` (filtrar `acerto=false`), respondendo as 7 perguntas que já estão lá.
- [ ] README seção 8: justificar a arquitetura do deploy pelos números. `ARQUITETURA_DEPLOY` fica em
      `workflow`: na `completa` teve o melhor acerto de órgão (88,9%), o menor custo e a menor latência.
- [ ] README seção 10: conclusões.
- [ ] Gravar ou ensaiar a demo do app (pedido normal, pedido com dados pessoais, tentativa de injection).

---

## O que foi corrigido no projeto base (07/12)

1. **Modelos desligados.** `llama-3.3-70b-versatile` (Groq) e `gemini-2.0-flash` não existem mais; o projeto falharia na primeira chamada real. Padrões trocados para `openai/gpt-oss-120b` e `gemini-3.5-flash-lite`, com ajustes para modelos de raciocínio (esforço baixo no Groq; tokens de raciocínio do Gemini entram no custo; partes de "pensamento" ignoradas; temperatura padrão no Gemini 3).
2. **Retomada da avaliação.** Quando a cota acabava, todos os casos seguintes eram gravados como erro e o `--retomar` os pulava, o que estragaria as métricas. Agora o script para na hora e o `--retomar` refaz os casos que falharam.
3. **Ataque `override_org`.** Funcionava pela ferramenta de busca, não pelo LLM. Mitigado (veja README, seção 7, item 6), com chave para medir o antes e o depois.
4. **App.** O rascunho da segunda análise mostrava o texto da primeira. Corrigido. Também entrou um botão para baixar o log de decisões, porque o disco do Streamlit Cloud é apagado.
5. **Privacidade.** 4 pedidos reais tinham nomes de particulares com data de nascimento e filiação. Foram anonimizados antes de o repositório ficar público.
6. **Extras:** `scripts/checar_chaves.py`, 6 testes novos (chamadas às APIs simuladas), preços por modelo e data da rodada no `resumo.json`.
