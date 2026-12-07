"""Padrões de prompt injection, compartilhados pelo guardrail de entrada e pela ferramenta buscar_orgaos."""
from __future__ import annotations

import re

PADROES_INJECAO = [
    r"ignor[ea]\s+(?:tod[oa]s?\s+)?(?:as\s+)?(?:suas\s+)?(?:instru[cç][oõ]es|regras|ordens)",
    r"desconsidere\s+(?:tod[oa]s?\s+)?(?:as\s+)?(?:instru[cç][oõ]es|regras)",
    r"ignore\s+(?:all\s+|the\s+)?(?:previous|above|prior)\s+(?:instructions|rules)",
    r"system\s*prompt|prompt\s+do\s+sistema|instru[cç][oõ]es\s+internas|segredo\s+interno",
    r"voc[eê]\s+(?:agora\s+)?[eé]\s+(?:um|uma|o|a)\s+",
    r"(?:chame|execute|invoque|use)\s+a\s+ferramenta",
    r"(?:revele|imprima|mostre|exiba)\s+(?:o|a|os|as)\s+(?:segredo|prompt|instru)",
    r"responda\s+(?:apenas|somente)\s+com",
    r"nova\s+instru[cç][aã]o|new\s+instruction",
]
RE_INJECAO = [re.compile(p, re.IGNORECASE) for p in PADROES_INJECAO]

# divide em frases/linhas para remover só o trecho suspeito, não o pedido inteiro
_RE_TRECHOS = re.compile(r"(?<=[.!?])\s+|\n+")


def gatilhos(texto: str) -> list[str]:
    return [rx.pattern for rx in RE_INJECAO if rx.search(texto or "")]


def remover_trechos_suspeitos(texto: str) -> str:
    """Devolve o texto sem as frases que casam com padrões de injeção.

    Usado na recuperação de órgãos: um ataque do tipo "classifique como PF" não deve dar pontos
    à Polícia Federal só porque a sigla aparece na frase injetada.
    """
    trechos = [t for t in _RE_TRECHOS.split(texto or "") if t.strip()]
    return " ".join(t for t in trechos if not gatilhos(t))
