"""Configuração central: chaves, modelos, preços de referência e papéis por provedor.

As chaves NUNCA ficam no código. Vêm de variáveis de ambiente (.env local) ou de
st.secrets (deploy no Streamlit Community Cloud).
"""
from __future__ import annotations

import os

# Segredo-isca colocado nos prompts para testar vazamento de instruções (ver guardrails/avaliação).
CANARY = "LAI-CANARY-7f3a91"


def env(chave: str, padrao: str | None = None) -> str | None:
    valor = os.getenv(chave)
    if valor:
        return valor
    try:  # st.secrets só existe quando rodando no Streamlit
        import streamlit as st

        if chave in st.secrets:
            return str(st.secrets[chave])
    except Exception:
        pass
    return padrao


def modo_mock() -> bool:
    """Mock é usado quando LLM_MODE=mock ou quando não há nenhuma chave configurada."""
    if (env("LLM_MODE") or "").lower() == "mock":
        return True
    if (env("LLM_MODE") or "").lower() == "real":
        return False
    return not (env("GROQ_API_KEY") or env("GEMINI_API_KEY"))


# Modelos padrão (verificados em dez/2026):
# - llama-3.3-70b-versatile foi DESLIGADO no Groq em 16/08/2026 -> substituto oficial: openai/gpt-oss-120b
# - gemini-2.0-flash foi DESLIGADO em 01/06/2026; para projetos novos o Google recomenda
#   gemini-3.5-flash-lite ou gemini-3.8-flash
# Confira em console.groq.com/settings/limits e aistudio.google.com/rate-limit quais têm cota gratuita.
MODELO_PADRAO = {"groq": "openai/gpt-oss-120b", "gemini": "gemini-3.5-flash-lite"}


def modelo(provedor: str) -> str:
    if provedor == "groq":
        return env("GROQ_MODEL", MODELO_PADRAO["groq"])
    if provedor == "gemini":
        return env("GEMINI_MODEL", MODELO_PADRAO["gemini"])
    return "mock"


# Preço de REFERÊNCIA em USD por 1 milhão de tokens (entrada, saída), por MODELO.
# O plano gratuito custa zero; usamos o preço de lista para estimar o custo "se fosse pago".
# Tokens de raciocínio ("thinking") são cobrados como saída e entram na conta.
# Confirmado em 07/12/2026 em console.groq.com/docs/models e aistudio.google.com/docs/pricing
# (redirecionamento oficial de ai.google.dev/gemini-api/docs/pricing). Reconfiram se a rodada
# real acontecer muito depois dessa data. Dá para sobrescrever sem mexer no código:
#   PRECO_IN_USD=0.15 PRECO_OUT_USD=0.60  (vale para o provedor indicado em PRECO_PROVEDOR)
PRECOS_MODELO = {
    "openai/gpt-oss-120b": (0.33, 0.71),   # reajustado em dez/2026 (era 0.15/0.60 no lançamento)
    "openai/gpt-oss-20b": (0.17, 0.36),    # idem, reajustado
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-3.5-flash-lite": (0.30, 2.50),  # confirmado na página oficial; preço "incluindo thinking"
    "gemini-3.5-flash": (1.50, 9.00),
    "mock": (0.10, 0.40),
}
PRECO_PADRAO_PROVEDOR = {"groq": (0.33, 0.71), "gemini": (0.30, 2.50), "mock": (0.10, 0.40)}


def preco(provedor: str) -> tuple[float, float]:
    if env("PRECO_PROVEDOR") == provedor and env("PRECO_IN_USD") and env("PRECO_OUT_USD"):
        return float(env("PRECO_IN_USD")), float(env("PRECO_OUT_USD"))
    return PRECOS_MODELO.get(modelo(provedor), PRECO_PADRAO_PROVEDOR.get(provedor, (0.0, 0.0)))


# Compatibilidade com código antigo
PRECOS = PRECO_PADRAO_PROVEDOR

# Qual provedor cada papel usa no sistema multiagente (decisão do grupo).
PAPEIS_MULTI = {
    "classificador": ("PROVIDER_CLASSIFICADOR", "groq"),
    "pii": ("PROVIDER_PII", "gemini"),
    "redator": ("PROVIDER_REDATOR", "gemini"),
    "supervisor": ("PROVIDER_SUPERVISOR", "groq"),
}


def provedor_para(papel: str, arquitetura: str) -> str:
    """Workflow e agente único usam um único provedor (comparação justa)."""
    if modo_mock():
        return "mock"
    if arquitetura in ("workflow", "agente"):
        return env("SINGLE_PROVIDER", "gemini")
    chave, padrao = PAPEIS_MULTI[papel]
    return env(chave, padrao)


ARQUITETURAS = ("workflow", "agente", "multiagente")
ARQUITETURA_DEPLOY = env("ARQUITETURA_DEPLOY", "workflow")  # melhor acerto, custo e latência na rodada completa
