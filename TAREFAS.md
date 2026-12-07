# O que falta — divisão sugerida

Estado em 07/12/2026: o código roda, os 15 testes passam, o app abre, e as três arquiteturas rodam nos 123 casos em modo simulado.
**Nenhum número real existe ainda**: tudo o que vai para o README e os slides depende das rodadas com Groq e Gemini.

As três frentes podem começar **hoje** em paralelo. Só a análise final (frente 3, parte B) espera a frente 1.

---

## Frente 1: chaves e rodadas reais (quem tiver tempo de deixar rodando)

Precisa de: conta no Groq (console.groq.com) e no Google AI Studio (aistudio.google.com), as duas grátis.

- [ ] Criar as chaves, copiar `.env.example` para `.env` e preencher (o `.env` **não** vai para o GitHub).
- [ ] `python scripts/checar_chaves.py`: as duas linhas precisam dar `OK`. Se der "modelo indisponível", ver os modelos com cota grátis no console e trocar `GROQ_MODEL`/`GEMINI_MODEL`.
- [ ] Rodada curta (52 casos): `python scripts/rodar_avaliacao.py --nome rodada1 --pausa 2`
- [ ] Rodada completa (123 casos), **provavelmente em 2 ou 3 dias** por causa da cota: `--nome completa --completo --pausa 2`, e nos dias seguintes o mesmo comando com `--retomar`.
- [ ] Rodada só de ataques **sem** a mitigação da busca, para o antes/depois:
      `MITIGACAO_BUSCA=0 python scripts/rodar_avaliacao.py --nome ataques_sem_mitigacao --n-real 0 --n-pii 0 --n-ataque 15`
- [ ] Multiagente com um provedor só (separa o efeito do modelo do efeito da arquitetura):
      `PROVIDER_CLASSIFICADOR=gemini PROVIDER_SUPERVISOR=gemini python scripts/rodar_avaliacao.py --arquiteturas multiagente --nome multi_um_modelo`
- [ ] Commitar as pastas `results/<rodada>/` e avisar o grupo.

## Frente 2: repositório, deploy e conferências (pode começar já)

- [ ] Criar o repositório público no GitHub e subir o código (conferir que `.env` e o CSV da CGU **não** subiram).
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

A. Pode começar já:
- [ ] Estrutura dos slides (`slides/apresentacao.pdf`): problema e usuário, arquitetura (as três), segurança, metodologia de avaliação, resultados, falhas, escolha e demo.
- [ ] Texto das partes que não dependem de número: problema, decisões de projeto, ameaças e mitigações (tirar do README).

B. Depois das rodadas reais:
- [ ] README seção 6: tabela de `results/completa/resumo.md`, com modelos, data e número de casos.
- [ ] README seção 7: casos de falha a partir de `detalhe_*.jsonl` (filtrar `acerto=false`), respondendo as 7 perguntas que já estão lá.
- [ ] README seção 8: escolher a arquitetura do deploy pelos números e ajustar `ARQUITETURA_DEPLOY`.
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
