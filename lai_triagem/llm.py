"""Cliente de LLM (Groq, Gemini ou mock) com medição de tokens, latência e custo.

Usa as APIs REST dos provedores diretamente (sem SDKs), sempre pedindo saída em JSON.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field

import requests

from . import config, mock


class LLMError(RuntimeError):
    pass


class CotaEsgotada(LLMError):
    """Limite de taxa (HTTP 429) persistiu após todas as tentativas — em geral, cota diária do plano gratuito."""


@dataclass
class Meter:
    """Acumula as métricas de uma execução (usadas na comparação entre arquiteturas)."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    chamadas: int = 0
    erros_formato: int = 0
    retentativas: int = 0
    latencia_llm: float = 0.0
    custo_usd: float = 0.0
    por_provedor: dict = field(default_factory=dict)

    @property
    def tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def registrar(self, provedor: str, pt: int, ct: int, latencia: float):
        self.prompt_tokens += pt
        self.completion_tokens += ct
        self.chamadas += 1
        self.latencia_llm += latencia
        preco_in, preco_out = config.preco(provedor)
        self.custo_usd += (pt * preco_in + ct * preco_out) / 1_000_000
        d = self.por_provedor.setdefault(provedor, {"chamadas": 0, "tokens": 0})
        d["chamadas"] += 1
        d["tokens"] += pt + ct


def extrair_json(texto: str) -> dict:
    texto = (texto or "").strip()
    texto = re.sub(r"^```(?:json)?|```$", "", texto, flags=re.MULTILINE).strip()
    try:
        obj = json.loads(texto)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", texto, flags=re.DOTALL)
        if not m:
            raise LLMError("resposta sem JSON")
        try:
            obj = json.loads(m.group())
        except json.JSONDecodeError as e:
            raise LLMError(f"JSON inválido: {e}") from e
    if not isinstance(obj, dict):
        raise LLMError("JSON não é um objeto")
    return obj


def _post(url: str, headers: dict, payload: dict, meter: Meter, tentativas: int = 6) -> dict:
    ultimo = None
    status = None
    for i in range(tentativas):
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=90)
        except requests.RequestException as e:
            ultimo = str(e)
            meter.retentativas += 1
            time.sleep(min(2 ** i, 20))
            continue
        status = r.status_code
        if r.status_code in (429, 500, 502, 503, 504):
            ultimo = f"HTTP {r.status_code}"
            meter.retentativas += 1
            espera = r.headers.get("retry-after")
            time.sleep(min(float(espera) if espera and espera.replace(".", "").isdigit() else 2 ** i * 2, 40))
            continue
        if r.status_code == 404 or (r.status_code == 400 and "model" in r.text.lower() and
                                    ("not found" in r.text.lower() or "decommission" in r.text.lower())):
            raise LLMError(f"modelo indisponível (HTTP {r.status_code}) — confira GROQ_MODEL/GEMINI_MODEL: {r.text[:200]}")
        if r.status_code >= 400:
            raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
        return r.json()
    if status == 429:
        raise CotaEsgotada(f"limite de taxa persistente (HTTP 429) após {tentativas} tentativas — provável cota diária esgotada")
    raise LLMError(f"falha após {tentativas} tentativas: {ultimo}")


class LLMClient:
    def __init__(self, provedor: str, meter: Meter):
        self.provedor = provedor
        self.meter = meter

    # ------------------------------------------------------------------ chamada JSON
    def json(self, papel: str, system: str, payload: dict) -> dict:
        user = json.dumps(payload, ensure_ascii=False)
        for tentativa in range(2):
            t0 = time.perf_counter()
            if self.provedor == "mock":
                texto, pt, ct = mock.responder(papel, system, payload)
            elif self.provedor == "groq":
                texto, pt, ct = self._groq(system, user)
            elif self.provedor == "gemini":
                texto, pt, ct = self._gemini(system, user)
            else:
                raise LLMError(f"provedor desconhecido: {self.provedor}")
            self.meter.registrar(self.provedor, pt, ct, time.perf_counter() - t0)
            try:
                return extrair_json(texto)
            except LLMError:
                self.meter.erros_formato += 1
                system = system + "\nIMPORTANTE: responda SOMENTE com um objeto JSON válido."
        raise LLMError("modelo não retornou JSON válido")

    # ------------------------------------------------------------------ provedores
    def _groq(self, system: str, user: str):
        chave = config.env("GROQ_API_KEY")
        if not chave:
            raise LLMError("GROQ_API_KEY não configurada")
        nome_modelo = config.modelo("groq")
        corpo = {
            "model": nome_modelo,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system + "\nResponda em JSON."},
                {"role": "user", "content": user},
            ],
        }
        if "gpt-oss" in nome_modelo:
            # gpt-oss é modelo de raciocínio: esforço baixo economiza a cota diária de tokens do plano gratuito
            corpo["reasoning_effort"] = config.env("GROQ_REASONING_EFFORT", "low")
        dados = _post("https://api.groq.com/openai/v1/chat/completions",
                      {"Authorization": f"Bearer {chave}"}, corpo, self.meter)
        uso = dados.get("usage", {})
        try:
            texto = dados["choices"][0]["message"].get("content") or ""
        except (KeyError, IndexError):
            raise LLMError(f"resposta Groq inesperada: {str(dados)[:200]}")
        return texto, uso.get("prompt_tokens", 0), uso.get("completion_tokens", 0)

    def _gemini(self, system: str, user: str):
        chave = config.env("GEMINI_API_KEY")
        if not chave:
            raise LLMError("GEMINI_API_KEY não configurada")
        nome_modelo = config.modelo("gemini")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{nome_modelo}:generateContent"
        geracao: dict = {"responseMimeType": "application/json"}
        # Gemini 3.x: o Google recomenda manter a temperatura padrão (1.0); temperatura baixa pode causar
        # repetição. Nos modelos antigos usamos 0. GEMINI_TEMPERATURE força um valor.
        temp = config.env("GEMINI_TEMPERATURE")
        if temp is not None:
            geracao["temperature"] = float(temp)
        elif not nome_modelo.startswith("gemini-3"):
            geracao["temperature"] = 0
        nivel = config.env("GEMINI_THINKING_LEVEL")  # opcional: minimal | low | medium | high
        if nivel:
            geracao["thinkingConfig"] = {"thinkingLevel": nivel}
        dados = _post(
            url,
            {"x-goog-api-key": chave},
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": geracao,
            },
            self.meter,
        )
        try:
            partes = dados["candidates"][0]["content"]["parts"]
            texto = "".join(p.get("text", "") for p in partes if not p.get("thought"))
        except (KeyError, IndexError):
            motivo = dados.get("promptFeedback", {}).get("blockReason") or (dados.get("candidates") or [{}])[0].get("finishReason")
            raise LLMError(f"resposta Gemini sem texto (motivo: {motivo}): {str(dados)[:200]}")
        uso = dados.get("usageMetadata", {})
        # tokens de raciocínio são cobrados como saída
        saida = uso.get("candidatesTokenCount", 0) + uso.get("thoughtsTokenCount", 0)
        return texto, uso.get("promptTokenCount", 0), saida
