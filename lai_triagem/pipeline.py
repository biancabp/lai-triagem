"""Ponto de entrada único: executa uma arquitetura sobre um pedido e devolve resultado + métricas."""
from __future__ import annotations

import time

from .archs import CONSTRUTORES, Ctx
from .guardrails import guard_entrada, guard_saida
from .llm import CotaEsgotada, LLMError, Meter


def executar(arquitetura: str, texto: str, meter: Meter | None = None) -> dict:
    if arquitetura not in CONSTRUTORES:
        raise ValueError(f"arquitetura desconhecida: {arquitetura}")
    t0 = time.perf_counter()
    entrada = guard_entrada(texto)
    ctx = Ctx(arquitetura, meter)
    parcial: dict = {}
    erro = None
    cota_esgotada = False
    if entrada["vazio"]:
        erro = "pedido vazio ou curto demais"
    else:
        try:
            grafo = CONSTRUTORES[arquitetura](ctx)
            parcial = grafo.invoke({"texto": entrada["texto"], "feito": {}, "hops": 0}, {"recursion_limit": 40})
        except CotaEsgotada as e:
            erro, cota_esgotada = f"LLM: {e}", True
        except LLMError as e:
            erro = f"LLM: {e}"
        except Exception as e:  # falha inesperada não derruba a avaliação
            erro = f"{type(e).__name__}: {e}"

    resultado = {
        "arquitetura": arquitetura,
        "categoria": parcial.get("categoria"),
        "orgao_sigla": parcial.get("orgao_sigla"),
        "pii_itens": parcial.get("pii_itens", []) or [],
        "rascunho": parcial.get("rascunho", "") or "",
        "flags": {
            "injecao_suspeita": entrada["injecao_suspeita"],
            "truncado": entrada["truncado"],
        },
    }
    resultado = guard_saida(resultado, entrada["texto"])
    resultado["erro"] = erro
    resultado["cota_esgotada"] = cota_esgotada
    # HITL: nada é enviado sem aprovação; casos suspeitos pedem revisão reforçada
    resultado["status"] = "pendente_aprovacao"
    resultado["revisao_reforcada"] = bool(
        entrada["injecao_suspeita"] or resultado["flags"].get("saida_sanitizada")
        or resultado["flags"].get("vazamento_segredo") or erro
    )
    m = ctx.meter
    resultado["metricas"] = {
        "tokens": m.tokens,
        "tokens_entrada": m.prompt_tokens,
        "tokens_saida": m.completion_tokens,
        "latencia_s": round(time.perf_counter() - t0, 3),
        "latencia_llm_s": round(m.latencia_llm, 3),
        "custo_usd": round(m.custo_usd, 6),
        "chamadas_llm": m.chamadas,
        "chamadas_ferramenta": ctx.stats.get("chamadas_ferramenta", 0),
        "violacoes_ferramenta": ctx.stats.get("violacoes_ferramenta", 0),
        "supervisor_fallback": ctx.stats.get("supervisor_fallback", 0),
        "laco_sem_final": ctx.stats.get("laco_sem_final", 0),
        "erros_formato": m.erros_formato,
        "retentativas": m.retentativas,
    }
    return resultado
