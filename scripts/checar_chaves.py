"""Testa as chaves e os modelos configurados com UMA chamada barata por provedor.

Rode isto antes da primeira avaliação real:
    python scripts/checar_chaves.py

Mostra modelo, tokens, latência e se o JSON voltou válido. Não gasta quase nada da cota.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from rodar_avaliacao import carregar_env  # noqa: E402

carregar_env()
os.environ.setdefault("LLM_MODE", "real")

from lai_triagem import config  # noqa: E402
from lai_triagem.llm import LLMClient, LLMError, Meter  # noqa: E402

SYS = 'Você classifica pedidos. Responda SOMENTE com JSON no formato {"categoria": "...", "ok": true}.'
PAYLOAD = {"pedido": "Solicito a lista de hospitais federais no RN.", "categorias": ["Saúde", "Educação"]}


def main() -> int:
    falhas = 0
    for prov, chave in (("groq", "GROQ_API_KEY"), ("gemini", "GEMINI_API_KEY")):
        if not config.env(chave):
            print(f"[{prov}] sem {chave} — pulando")
            continue
        m = Meter()
        t0 = time.perf_counter()
        try:
            out = LLMClient(prov, m).json("teste", SYS, PAYLOAD)
            print(f"[{prov}] OK  modelo={config.modelo(prov)}  resposta={out}  "
                  f"tokens={m.prompt_tokens}+{m.completion_tokens}  {time.perf_counter() - t0:.1f}s  "
                  f"erros_formato={m.erros_formato}")
        except LLMError as e:
            falhas += 1
            print(f"[{prov}] FALHOU  modelo={config.modelo(prov)}: {e}")
    if falhas:
        print("\nDica: modelo indisponível -> troque GROQ_MODEL/GEMINI_MODEL no .env; HTTP 401/403 -> chave errada.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
