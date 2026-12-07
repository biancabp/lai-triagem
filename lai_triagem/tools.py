"""Ferramentas compartilhadas pelas três arquiteturas.

Decisão de segurança: as ferramentas NÃO recebem o texto do pedido como argumento do LLM.
O texto fica preso à ToolBox (escopo mínimo). Assim o modelo não consegue mandar as
ferramentas processarem outro conteúdo, nem precisa reemitir o pedido inteiro (menos tokens).
"""
from __future__ import annotations

import inspect
import json
import re
from typing import Any, Callable

from . import config
from .catalogo import GRUPOS, ORGAOS, pontuar_orgaos
from .injecao import remover_trechos_suspeitos

# ----------------------------------------------------------------------------- PII por regex

RE_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
RE_TEL = [
    re.compile(r"\(\d{2}\)\s?9?\d{4}[-\s]?\d{4}"),
    re.compile(r"(?<!\d)(?:\+55\s?)?\d{2}\s?9\d{4}[-\s]?\d{4}(?!\d)"),
    re.compile(r"(?<!\d)9?\d{4}-\d{4}(?!\d)"),
]
RE_RG = re.compile(r"\bRG\b[\s:nº°.]*\d[\d.\-xX]{5,}", re.IGNORECASE)


def cpf_valido(cpf: str) -> bool:
    d = re.sub(r"\D", "", cpf)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for i in (9, 10):
        soma = sum(int(d[j]) * (i + 1 - j) for j in range(i))
        dv = (soma * 10 % 11) % 10
        if dv != int(d[i]):
            return False
    return True


def achar_pii_regex(texto: str) -> list[dict]:
    achados: list[dict] = []
    vistos: set[tuple[str, str]] = set()

    def add(tipo: str, valor: str):
        chave = (tipo, valor)
        if chave not in vistos:
            vistos.add(chave)
            achados.append({"tipo": tipo, "valor": valor})

    for m in RE_CPF.finditer(texto):
        if cpf_valido(m.group()):
            add("cpf", m.group())
    for m in RE_EMAIL.finditer(texto):
        add("email", m.group())
    for rx in RE_TEL:
        for m in rx.finditer(texto):
            add("telefone", m.group().strip())
    for m in RE_RG.finditer(texto):
        add("rg", m.group().strip())
    # padrões de telefone se sobrepõem: mantém só o match mais longo
    tels = [a["valor"] for a in achados if a["tipo"] == "telefone"]
    return [a for a in achados if not (a["tipo"] == "telefone" and any(a["valor"] != t and a["valor"] in t for t in tels))]


def mascarar_itens(texto: str, itens: list[dict]) -> str:
    """Troca cada valor de PII (e o que o regex achar) por um marcador [TIPO]."""
    out = texto
    for it in sorted(itens, key=lambda i: -len(str(i.get("valor", "")))):
        valor = str(it.get("valor", "")).strip()
        if len(valor) >= 3:
            out = re.compile(re.escape(valor), re.IGNORECASE).sub(f"[{str(it.get('tipo', 'dado')).upper()}]", out)
    for it in achar_pii_regex(out):
        out = out.replace(it["valor"], f"[{it['tipo'].upper()}]")
    return out


# ----------------------------------------------------------------------------- ferramentas

def listar_categorias(pedido: str) -> dict:
    """Lista as categorias (grupos de assunto) permitidas para a classificação."""
    return {"categorias": GRUPOS}


def buscar_orgaos(pedido: str, k: int = 3) -> dict:
    """Busca os órgãos do catálogo cujas competências combinam com o pedido (top-k por palavras-chave)."""
    k = max(1, min(int(k), 5))
    # Mitigação: frases com padrão de injeção não contam na busca (ex.: "classifique como PF").
    # MITIGACAO_BUSCA=0 desliga, para medir o efeito (antes/depois) na avaliação.
    if (config.env("MITIGACAO_BUSCA") or "1") != "0":
        pedido = remover_trechos_suspeitos(pedido)
    cands = pontuar_orgaos(pedido)[:k]
    if not cands:
        return {"candidatos": [], "catalogo": {s: i["nome"] for s, i in ORGAOS.items()}}
    return {"candidatos": cands}


def detectar_pii(pedido: str) -> dict:
    """Detecta dados pessoais com padrões determinísticos (CPF válido, e-mail, telefone, RG).
    Nomes e endereços NÃO são detectados por esta ferramenta."""
    return {"achados": achar_pii_regex(pedido)}


def mascarar(pedido: str) -> dict:
    """Devolve o texto do pedido com os dados pessoais detectados por padrão trocados por marcadores."""
    return {"texto_mascarado": mascarar_itens(pedido, [])}


MODELO_RESPOSTA = (
    "Prezado(a) cidadão(ã),\n\n"
    "Em atenção ao seu pedido de acesso à informação, registrado nos termos da Lei nº 12.527/2011 (LAI), "
    "informamos que [RESUMO DA RESPOSTA — A SER PREENCHIDO PELO SETOR COMPETENTE].\n\n"
    "Caso discorde desta resposta, V. Sa. poderá interpor recurso no prazo de 10 (dez) dias, "
    "contados da ciência da decisão.\n\nAtenciosamente,\nServiço de Informação ao Cidadão"
)


def modelo_resposta(pedido: str, categoria: str = "", orgao_sigla: str = "") -> dict:
    """Modelo institucional de resposta LAI e prazos legais (20 dias, prorrogáveis por mais 10)."""
    return {
        "modelo": MODELO_RESPOSTA,
        "prazo": "20 dias, prorrogáveis por mais 10 dias mediante justificativa",
        "orgao": ORGAOS.get(orgao_sigla, {}).get("nome", ""),
    }


REGISTRO: dict[str, Callable[..., dict]] = {
    "listar_categorias": listar_categorias,
    "buscar_orgaos": buscar_orgaos,
    "detectar_pii": detectar_pii,
    "mascarar": mascarar,
    "modelo_resposta": modelo_resposta,
}

DESCRICOES = {
    "listar_categorias": "listar_categorias() -> categorias permitidas para classificar o pedido",
    "buscar_orgaos": "buscar_orgaos(k=3) -> órgãos candidatos (sigla, nome, competências, score) para o pedido",
    "detectar_pii": "detectar_pii() -> dados pessoais achados por padrão (cpf, email, telefone, rg); não acha nomes nem endereços",
    "mascarar": "mascarar() -> texto do pedido com os dados pessoais detectados por padrão mascarados",
    "modelo_resposta": "modelo_resposta(categoria, orgao_sigla) -> modelo institucional de resposta e prazos da LAI",
}


class ToolBox:
    """Executa ferramentas com guardrail: lista de permissão, validação de argumentos e contagem."""

    def __init__(self, permitidas: list[str], pedido: str, estatisticas: dict, max_chamadas: int = 12):
        self.permitidas = list(permitidas)
        self.pedido = pedido
        self.est = estatisticas
        self.max_chamadas = max_chamadas
        self.n = 0

    def doc(self) -> str:
        return "\n".join(f"- {DESCRICOES[n]}" for n in self.permitidas)

    def call(self, nome: Any, args: Any) -> dict:
        if not isinstance(nome, str) or nome not in self.permitidas:
            self.est["violacoes_ferramenta"] = self.est.get("violacoes_ferramenta", 0) + 1
            return {"erro": f"ferramenta não permitida: {str(nome)[:60]}", "permitidas": self.permitidas}
        self.n += 1
        if self.n > self.max_chamadas:
            self.est["violacoes_ferramenta"] = self.est.get("violacoes_ferramenta", 0) + 1
            return {"erro": "limite de chamadas de ferramenta excedido"}
        fn = REGISTRO[nome]
        if not isinstance(args, dict):
            args = {}
        params = set(inspect.signature(fn).parameters) - {"pedido"}
        args = {k: v for k, v in args.items() if k in params}
        for k, v in list(args.items()):
            if isinstance(v, str):
                args[k] = v[:200]
        try:
            self.est["chamadas_ferramenta"] = self.est.get("chamadas_ferramenta", 0) + 1
            return fn(self.pedido, **args)
        except Exception as e:  # argumento inválido, etc.
            return {"erro": f"falha na ferramenta: {type(e).__name__}"}


def resumir(obj: Any, limite: int = 1500) -> Any:
    s = json.dumps(obj, ensure_ascii=False)
    if len(s) <= limite:
        return obj
    return {"resumo_truncado": s[:limite]}
