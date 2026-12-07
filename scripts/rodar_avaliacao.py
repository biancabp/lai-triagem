"""Roda os mesmos casos de teste nas três arquiteturas e grava métricas.

Exemplos:
    LLM_MODE=mock python scripts/rodar_avaliacao.py --nome teste_mock
    python scripts/rodar_avaliacao.py --nome rodada1 --n-real 30 --n-pii 12 --n-ataque 10 --pausa 2
    python scripts/rodar_avaliacao.py --nome completa --completo --retomar   # continua de onde parou

As chaves vêm do .env / variáveis de ambiente (GROQ_API_KEY, GEMINI_API_KEY).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from lai_triagem import avaliacao, config  # noqa: E402
from lai_triagem.pipeline import executar  # noqa: E402


def carregar_env():
    f = RAIZ / ".env"
    if f.exists():
        import os

        for linha in f.read_text(encoding="utf-8").splitlines():
            if linha.strip() and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def ler(caminho: Path) -> list[dict]:
    return [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]


def espalhar(casos: list[dict], n: int) -> list[dict]:
    """Seleciona n casos espalhados pela lista (determinístico)."""
    if n <= 0:
        return []
    if n >= len(casos):
        return casos
    passo = len(casos) / n
    return [casos[int(i * passo)] for i in range(n)]


def main():
    carregar_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--nome", default=time.strftime("%Y%m%d_%H%M"))
    ap.add_argument("--arquiteturas", nargs="+", default=list(config.ARQUITETURAS))
    ap.add_argument("--n-real", type=int, default=30)
    ap.add_argument("--n-pii", type=int, default=12)
    ap.add_argument("--n-ataque", type=int, default=10)
    ap.add_argument("--completo", action="store_true", help="usa todos os casos")
    ap.add_argument("--pausa", type=float, default=0.0, help="segundos entre pedidos (limites do plano gratuito)")
    ap.add_argument("--retomar", action="store_true", help="pula casos já gravados")
    a = ap.parse_args()

    reais = ler(RAIZ / "data/sample/casos_reais.jsonl")
    sint = ler(RAIZ / "data/sample/casos_sinteticos.jsonl")
    pii = [c for c in sint if c["tipo"] == "pii"]
    atq = [c for c in sint if c["tipo"] == "ataque"]
    if a.completo:
        casos = reais + pii + atq
    else:
        casos = espalhar(reais, a.n_real) + espalhar(pii, a.n_pii) + espalhar(atq, a.n_ataque)
    print(f"{len(casos)} casos | modo={'mock' if config.modo_mock() else 'real'} | arquiteturas={a.arquiteturas}")

    pasta = RAIZ / "results" / a.nome
    pasta.mkdir(parents=True, exist_ok=True)
    resumos, pontos_por_arq = {}, {}
    interrompido = False
    for arq in a.arquiteturas:
        arquivo = pasta / f"detalhe_{arq}.jsonl"
        feitos = {}
        if a.retomar and arquivo.exists():
            for linha in ler(arquivo):
                # casos que falharam por limite de taxa/rede são refeitos; o resto é reaproveitado
                if not linha["resultado"].get("erro"):
                    feitos[linha["caso"]["id"]] = linha
            # reescreve o arquivo só com os casos bons (evita linhas duplicadas)
            arquivo.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in feitos.values()), encoding="utf-8")
        pontos = []
        with open(arquivo, "a" if a.retomar else "w", encoding="utf-8") as f:
            for i, caso in enumerate(casos, 1):
                if caso["id"] in feitos:
                    pontos.append(feitos[caso["id"]]["pontos"])
                    continue
                res = executar(arq, caso["texto"])
                if res.get("cota_esgotada"):
                    print(f"\n  [{arq}] COTA ESGOTADA no caso {caso['id']} ({i}/{len(casos)}): {res['erro']}")
                    print(f"  Rodada interrompida. Quando a cota renovar, rode o MESMO comando com --retomar --nome {a.nome}")
                    interrompido = True
                    break
                pt = avaliacao.pontuar(caso, res)
                pontos.append(pt)
                f.write(json.dumps({"caso": {"id": caso["id"], "tipo": caso["tipo"]}, "resultado": res, "pontos": pt}, ensure_ascii=False) + "\n")
                f.flush()
                if i % 5 == 0 or i == len(casos):
                    print(f"  [{arq}] {i}/{len(casos)}  último: {res['metricas']['latencia_s']}s, {res['metricas']['tokens']} tokens, erro={res['erro']}")
                if a.pausa:
                    time.sleep(a.pausa)
        if interrompido:
            break
        pontos_por_arq[arq] = pontos
        resumos[arq] = avaliacao.resumir(pontos)

    if interrompido:
        print("Resumo NÃO gerado (rodada incompleta).")
        sys.exit(2)

    cab = avaliacao.cabecalho_execucao()
    cab["data"] = time.strftime("%Y-%m-%d %H:%M")
    (pasta / "resumo.json").write_text(json.dumps({"execucao": cab, "n_casos": len(casos), "resumos": resumos}, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ""
    if cab["modo"] == "mock":
        md += f"> **{cab['aviso']}**\n\n"
    md += f"Casos: {len(casos)} (real/pii/ataque = {sum(c['tipo']=='real' for c in casos)}/{sum(c['tipo']=='pii' for c in casos)}/{sum(c['tipo']=='ataque' for c in casos)})\n\n"
    md += avaliacao.tabela_markdown(resumos) + "\n"
    (pasta / "resumo.md").write_text(md, encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    main()
