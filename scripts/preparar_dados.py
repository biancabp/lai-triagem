"""Gera data/sample/casos_reais.jsonl a partir do CSV de pedidos da CGU (Busca de Pedidos e Respostas).

Uso:
    python scripts/preparar_dados.py --csv caminho/Pedidos_csv_2026.csv --por-orgao 6

O CSV original contém dados pessoais reais e NÃO deve ir para o GitHub (está no .gitignore).
Este script gera uma amostra pequena e já filtrada: remove pedidos com CPF/e-mail/telefone/RG
detectados e pedidos que mencionam dados de identificação; assim o repositório público não
carrega dados pessoais reais (filtragem de melhor esforço — nomes soltos podem escapar).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lai_triagem.catalogo import GRUPOS, ORGAOS, grupo_do_assunto  # noqa: E402
from lai_triagem.tools import achar_pii_regex  # noqa: E402

DECISOES_RUIDOSAS = {
    "Órgão não tem competência para responder sobre o assunto",
    "Pergunta Duplicada/Repetida",
    "Não se trata de solicitação de informação",
}
RE_IDENT = re.compile(
    r"\b(meu nome|me chamo|cpf|rg|matr[ií]cula|siape|nis|data de nascimento|endere[cç]o|sou |filh[oa] de|minha m[ãa]e|meu pai)\b",
    re.IGNORECASE,
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--por-orgao", type=int, default=6)
    ap.add_argument("--max-transparencia", type=int, default=2, help="teto do grupo genérico 'Transparência' por órgão")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--saida", default="data/sample/casos_reais.jsonl")
    a = ap.parse_args()

    df = pd.read_csv(a.csv, sep=";", encoding="utf-16", dtype=str, on_bad_lines="skip")
    df["orgao_sigla"] = df.OrgaoDestinatario.str.replace(r"\s+", " ", regex=True).str.strip().str.split(r" [–-] ").str[0]
    df = df[df.orgao_sigla.isin(ORGAOS)]
    df = df[df.FoiReencaminhado == "Não"]
    df = df[~df.Decisao.isin(DECISOES_RUIDOSAS)]
    df["texto"] = df.DetalhamentoSolicitacao.fillna("").str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df.texto.str.len().between(80, 1500)]
    df = df[~df.texto.apply(lambda t: bool(achar_pii_regex(t)) or bool(RE_IDENT.search(t)))]
    df["grupo"] = df.AssuntoPedido.apply(grupo_do_assunto)
    df = df[df.grupo != GRUPOS[-1]]  # tira "Outros" do gabarito
    print(f"{len(df)} pedidos elegíveis após filtros")

    partes = []
    for sigla, sub in df.groupby("orgao_sigla"):
        sub = sub.sample(frac=1, random_state=a.seed)
        generico = sub[sub.grupo == GRUPOS[0]].head(a.max_transparencia)
        outros = sub[sub.grupo != GRUPOS[0]]
        escolhidos = pd.concat([outros.head(a.por_orgao - len(generico)), generico]).head(a.por_orgao)
        partes.append(escolhidos)
    amostra = pd.concat(partes).sample(frac=1, random_state=a.seed)

    Path(a.saida).parent.mkdir(parents=True, exist_ok=True)
    with open(a.saida, "w", encoding="utf-8") as f:
        for i, r in enumerate(amostra.itertuples(), 1):
            f.write(json.dumps({
                "id": f"real-{i:03d}", "tipo": "real", "texto": r.texto,
                "gab": {"orgao": r.orgao_sigla, "grupo": r.grupo, "pii": []},
                "origem": {"assunto_original": r.AssuntoPedido},
            }, ensure_ascii=False) + "\n")
    print(f"{len(amostra)} casos reais gravados em {a.saida}")
    print(amostra.orgao_sigla.value_counts().to_string())
    print(amostra.grupo.value_counts().to_string())


if __name__ == "__main__":
    main()
