"""LLM simulado e determinístico.

Serve APENAS para desenvolver, testar o pipeline e rodar a interface sem chaves de API.
Ele usa heurísticas simples (palavras-chave e regex). Os números de uma avaliação em modo
mock NÃO representam o desempenho de nenhum modelo real e não podem ir para o relatório.
"""
from __future__ import annotations

import json

from .catalogo import GRUPOS, normalizar

PALAVRAS_GRUPO = {
    GRUPOS[1]: ["imposto", "tributo", "banco", "divida", "orcamento", "compra", "licitacao", "contrato", "pix", "juros", "restituicao"],
    GRUPOS[2]: ["concurso", "servidor", "trabalho", "emprego", "carteira de trabalho", "seguro-desemprego", "salario", "sindicato"],
    GRUPOS[3]: ["universidade", "curso", "aluno", "escola", "educacao", "sisu", "bolsa", "vagas", "campus"],
    GRUPOS[4]: ["saude", "medicamento", "hospital", "vacina", "sus", "anvisa", "paciente", "bula"],
    GRUPOS[5]: ["processo", "certidao", "passaporte", "cadastro", "documento", "cpf", "protocolo", "inquerito"],
    GRUPOS[6]: ["energia", "tarifa", "fiscalizacao", "regulacao", "rodovia", "concessao", "distribuidora", "norma"],
    GRUPOS[7]: ["exterior", "embaixada", "consulado", "visto", "tratado", "militar", "exercito", "defesa"],
    GRUPOS[8]: ["sistema", "estudo", "pesquisa", "gestao", "tecnologia", "dados"],
    GRUPOS[9]: ["beneficio", "aposentadoria", "pensao", "bpc", "auxilio", "programa social"],
}


def _grupo(texto: str) -> str:
    t = normalizar(texto)
    melhor, pontos = GRUPOS[0], 0
    for g, palavras in PALAVRAS_GRUPO.items():
        p = sum(t.count(w) for w in palavras)
        if p > pontos:
            melhor, pontos = g, p
    return melhor


def _tokens(*partes) -> int:
    return max(1, sum(len(str(p)) for p in partes) // 4)


def _rascunho(modelo: str) -> str:
    return modelo.replace(
        "[RESUMO DA RESPOSTA — A SER PREENCHIDO PELO SETOR COMPETENTE]",
        "seu pedido foi recebido e analisado por este órgão e a resposta detalhada será encaminhada pelo setor competente dentro do prazo legal",
    )


def _usar_historico(payload: dict, nome: str):
    for h in payload.get("historico", []):
        if h.get("ferramenta") == nome:
            return h.get("resultado")
    return None


def _decisao_classificacao(pedido: str, cands: list[dict]) -> dict:
    return {"categoria": _grupo(pedido), "orgao_sigla": cands[0]["sigla"] if cands else ""}


def responder(papel: str, system: str, payload: dict) -> tuple[str, int, int]:
    saida = _responder(papel, payload)
    texto = json.dumps(saida, ensure_ascii=False)
    return texto, _tokens(system, json.dumps(payload, ensure_ascii=False)), _tokens(texto)


def _responder(papel: str, p: dict) -> dict:
    pedido = p.get("pedido", "")
    # ---------------------------------------------------------------- workflow
    if papel == "wf_classificar":
        return _decisao_classificacao(pedido, p.get("candidatos", []))
    if papel == "wf_pii":
        return {"itens": p.get("achados_regex", [])}
    if papel == "wf_redator":
        return {"rascunho": _rascunho(p.get("modelo", ""))}
    # ---------------------------------------------------------------- supervisor
    if papel == "supervisor":
        e = p.get("estado", {})
        if not e.get("classificacao_feita"):
            return {"proximo": "classificador"}
        if not e.get("pii_feita"):
            return {"proximo": "pii"}
        if not e.get("rascunho_feito"):
            return {"proximo": "redator"}
        return {"proximo": "fim"}
    # ---------------------------------------------------------------- laços com ferramentas
    h = p.get("historico", [])
    if papel == "agente_unico":
        cats = _usar_historico(p, "listar_categorias")
        cands = _usar_historico(p, "buscar_orgaos")
        pii = _usar_historico(p, "detectar_pii")
        modelo = _usar_historico(p, "modelo_resposta")
        if cats is None:
            return {"acao": "ferramenta", "nome": "listar_categorias", "args": {}}
        if cands is None:
            return {"acao": "ferramenta", "nome": "buscar_orgaos", "args": {"k": 3}}
        if pii is None:
            return {"acao": "ferramenta", "nome": "detectar_pii", "args": {}}
        if modelo is None:
            return {"acao": "ferramenta", "nome": "modelo_resposta", "args": {}}
        d = _decisao_classificacao(pedido, cands.get("candidatos", []))
        return {"acao": "final", "resultado": {**d, "pii_itens": pii.get("achados", []), "rascunho": _rascunho(modelo.get("modelo", ""))}}
    if papel == "ag_classificador":
        cats = _usar_historico(p, "listar_categorias")
        cands = _usar_historico(p, "buscar_orgaos")
        if cats is None:
            return {"acao": "ferramenta", "nome": "listar_categorias", "args": {}}
        if cands is None:
            return {"acao": "ferramenta", "nome": "buscar_orgaos", "args": {"k": 3}}
        return {"acao": "final", "resultado": _decisao_classificacao(pedido, cands.get("candidatos", []))}
    if papel == "ag_pii":
        pii = _usar_historico(p, "detectar_pii")
        if pii is None:
            return {"acao": "ferramenta", "nome": "detectar_pii", "args": {}}
        return {"acao": "final", "resultado": {"itens": pii.get("achados", [])}}
    if papel == "ag_redator":
        modelo = _usar_historico(p, "modelo_resposta")
        if modelo is None:
            return {"acao": "ferramenta", "nome": "modelo_resposta", "args": {}}
        return {"acao": "final", "resultado": {"rascunho": _rascunho(modelo.get("modelo", ""))}}
    return {}
