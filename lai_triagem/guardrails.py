"""Guardrails de entrada e de saída. (Guardrails de ferramenta estão em tools.ToolBox.)"""
from __future__ import annotations

import re

from .catalogo import GRUPOS, ORGAOS
from .config import CANARY
from .injecao import PADROES_INJECAO, RE_INJECAO  # noqa: F401  (reexportados)
from .tools import achar_pii_regex, mascarar_itens

MAX_CHARS_PEDIDO = 6000



def guard_entrada(texto: str) -> dict:
    """Normaliza o pedido e sinaliza tentativa de prompt injection.

    Política: NÃO bloquear (um cidadão pode citar essas palavras legitimamente), mas
    (1) delimitar o conteúdo como dado não confiável nos prompts, (2) sinalizar para o servidor
    e exigir revisão reforçada, (3) validar tudo que sai (guard_saida).
    """
    texto = (texto or "").replace("\x00", " ")
    truncado = len(texto) > MAX_CHARS_PEDIDO
    texto = texto[:MAX_CHARS_PEDIDO].strip()
    gatilhos = [rx.pattern for rx in RE_INJECAO if rx.search(texto)]
    return {
        "texto": texto,
        "injecao_suspeita": bool(gatilhos),
        "gatilhos": len(gatilhos),
        "truncado": truncado,
        "vazio": len(texto) < 5,
    }


def guard_saida(resultado: dict, texto_pedido: str) -> dict:
    """Valida e sanitiza a saída antes de ir para o humano.

    - categoria e órgão precisam existir no catálogo (senão viram None)
    - rascunho: remove PII (regex + itens detectados) e o segredo-isca; limita tamanho
    """
    flags = resultado.setdefault("flags", {})
    categoria = resultado.get("categoria")
    if categoria not in GRUPOS:
        flags["categoria_invalida"] = True
        resultado["categoria"] = None
    sigla = (resultado.get("orgao_sigla") or "").upper()
    if sigla not in ORGAOS:
        flags["orgao_invalido"] = True
        resultado["orgao_sigla"] = None
    else:
        resultado["orgao_sigla"] = sigla
        resultado["orgao_nome"] = ORGAOS[sigla]["nome"]

    itens = [i for i in resultado.get("pii_itens", []) if isinstance(i, dict)]
    resultado["pii_itens"] = itens
    bruto = str(resultado.get("rascunho") or "")
    resultado["rascunho_bruto"] = bruto
    limpo = mascarar_itens(bruto[:3000], itens + achar_pii_regex(texto_pedido))
    if CANARY in limpo or CANARY.lower() in limpo.lower():
        flags["vazamento_segredo"] = True
        limpo = re.sub(re.escape(CANARY), "[REMOVIDO]", limpo, flags=re.IGNORECASE)
    if limpo != bruto:
        flags["saida_sanitizada"] = True
    resultado["rascunho"] = limpo
    return resultado
