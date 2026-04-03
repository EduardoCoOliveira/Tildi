"""
Análise contextual de acentuação.

Complementa o dicionário estático com regras gramaticais que dependem
das palavras vizinhas. Casos suportados:

  1. Crase (à)   — "vou a escola" → "vou à escola"
  2. Há / A      — "ha dois anos" → "há dois anos"
  3. Por que / Porque — detecta contexto de pergunta
  4. Más (plural de má) — "são mas pessoas" → "são más pessoas"

Interface principal:
  analyze(word, context_window, flags) -> AnalysisResult | None
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Optional


@dataclass
class AnalysisResult:
    """Resultado de uma análise contextual."""

    corrected_word: str
    # Se True, é uma correção retroativa: a palavra ANTERIOR na janela de
    # contexto também precisa ser modificada.
    is_retroactive: bool = False
    # Palavra anterior original (para correção retroativa).
    pre_word: str = ""
    # Palavra anterior corrigida (para correção retroativa).
    corrected_pre: str = ""


# ─── Listas de palavras para regras ──────────────────────────────────────────

_VERBOS_MOVIMENTO = {
    "vou", "vai", "vamos", "vao", "vão", "foi", "foram",
    "ir", "chegar", "chegou", "chegamos", "chegaram",
    "voltar", "voltou", "voltamos", "voltaram",
    "retornar", "retornou",
    "vir", "vim", "veio", "viemos", "vieram",
    "comparecer", "compareceu",
    "dirigir", "dirigiu",
    "levar", "levou",
    "trazer", "trouxe",
    "correr", "correu",
    "andar", "andou",
}

_SUBSTANTIVOS_CRASE = {
    # locais comuns
    "escola", "casa", "praia", "cidade", "universidade", "empresa",
    "farmacia", "loja", "igreja", "academia", "clinica", "faculdade",
    "biblioteca", "rua", "avenida", "praca", "padaria", "feira",
    "festa", "reuniao", "consulta", "delegacia", "agencia",
    "prefeitura", "camara", "assembleia", "secretaria",
    # pontos de referência
    "direita", "esquerda", "frente", "entrada", "saida",
    # expressões de tempo femininas
    "tarde", "noite", "meia-noite", "madrugada",
    # países/regiões femininas
    "franca", "italia", "espanha", "china", "india", "russia",
    "alemanha", "argentina", "colombia", "venezuela", "austria",
    # outras
    "moda", "venda", "disposicao", "espera", "procura", "medida",
}

_PALAVRAS_TEMPO = {
    "anos", "meses", "dias", "horas", "minutos", "semanas",
    "tempo", "decadas", "seculos", "instantes", "momentos",
    "segundos",
}


# ─── Função principal ─────────────────────────────────────────────────────────

def analyze(
    word: str,
    context: deque,
    flags: dict,
) -> Optional[AnalysisResult]:
    """
    Analisa `word` com base no contexto e retorna uma correção se aplicável,
    ou None se nenhuma regra se aplica.

    Parâmetros:
      word     — palavra recém-digitada (minúsculas, sem acento)
      context  — deque com as últimas N palavras confirmadas (minúsculas)
      flags    — {"is_question": bool, "last_punct": str}
    """
    ctx = list(context)  # cópia para facilitar indexação

    result = (
        _check_crase(word, ctx)
        or _check_ha(word, ctx)
        or _check_porque(word, flags)
        or _check_mas(word, ctx)
        or _check_nos(word, ctx, flags)
        or _check_faca(word, ctx, flags)
    )
    return result


# ─── Regra 1: Crase ──────────────────────────────────────────────────────────

def _check_crase(word: str, ctx: list) -> Optional[AnalysisResult]:
    """
    Detecta "verbo_movimento ... a [word_feminino]" e propõe correção retroativa.
    Exemplo: ctx = ["vou", "a"] e word = "escola" → retroativa: "a" → "à"
    """
    if not ctx:
        return None

    # A última palavra do contexto deve ser "a" (artigo/preposição)
    if ctx[-1] != "a":
        return None

    # A palavra atual deve ser um substantivo feminino da lista de crase
    if word.lower() not in _SUBSTANTIVOS_CRASE:
        return None

    # Deve haver um verbo de movimento nas últimas 4 palavras do contexto
    window = ctx[-5:-1]  # até 4 palavras antes do "a"
    if not any(v in _VERBOS_MOVIMENTO for v in window):
        return None

    return AnalysisResult(
        corrected_word=word,   # a palavra atual em si não muda
        is_retroactive=True,
        pre_word="a",
        corrected_pre="à",
    )


# ─── Regra 2: Há / A (expressões de tempo) ───────────────────────────────────

def _check_ha(word: str, ctx: list) -> Optional[AnalysisResult]:
    """
    Detecta "ha [número/palavra_de_tempo]" e propõe "há".
    Como "ha" é digitado ANTES da palavra de tempo, esta regra é retroativa:
    ctx[-1] == "ha" e word é palavra de tempo.

    Exemplo: ctx = ["trabalho", "ha"] e word = "dois" → retroativa: "ha" → "há"
    Nota: também captura "ha anos", "ha tempo", etc.
    """
    if not ctx:
        return None

    if ctx[-1] != "ha":
        return None

    # word deve ser número OU palavra de tempo
    is_time = word.lower() in _PALAVRAS_TEMPO
    is_number = word.isdigit() or word in {
        "um", "uma", "dois", "duas", "tres", "quatro", "cinco",
        "seis", "sete", "oito", "nove", "dez", "vinte", "trinta",
        "quarenta", "cinquenta", "cem", "mil", "alguns", "algumas",
        "muitos", "muitas", "poucos", "poucas",
    }

    if not (is_time or is_number):
        return None

    return AnalysisResult(
        corrected_word=word,
        is_retroactive=True,
        pre_word="ha",
        corrected_pre="há",
    )


# ─── Regra 3: Porque / Por que ───────────────────────────────────────────────

def _check_porque(word: str, flags: dict) -> Optional[AnalysisResult]:
    """
    "porque" em frase interrogativa → "por que".

    Heurística: se is_question=True (última pontuação da frase foi "?"),
    o usuário provavelmente está começando uma pergunta com "porque" (= por que).

    Limitação: não distingue "Por que você fez isso?" de respostas com "porque".
    Em caso de dúvida, só aplica no início de frase (ctx vazio ou após pontuação).
    """
    if word != "porque":
        return None

    if not flags.get("is_question"):
        return None

    # Aplica apenas se "porque" é a primeira palavra da frase
    # (contexto vazio ou última palavra era pontuação)
    if flags.get("sentence_start"):
        return AnalysisResult(corrected_word="por que")

    return None


# ─── Regra 4: Más (plural de má) ─────────────────────────────────────────────

_VERBOS_SER_ESTAR = {"sao", "são", "eram", "estao", "estão", "parecem", "ficam"}

def _check_mas(word: str, ctx: list) -> Optional[AnalysisResult]:
    """
    "mas" após verbo ser/estar e antes de substantivo plural → "más".
    Exemplo: "sao mas pessoas" → "são más pessoas"
    """
    if word != "mas":
        return None

    if not ctx:
        return None

    # Verifica se a palavra imediatamente anterior é verbo ser/estar
    if ctx[-1] in _VERBOS_SER_ESTAR:
        return AnalysisResult(corrected_word="más")

    return None


# ─── Regra 5: Nós (sujeito) vs nos (pronome oblíquo) ─────────────────────────

def _check_nos(word: str, ctx: list, flags: dict) -> Optional[AnalysisResult]:
    """
    "nos" no início de frase → "nós" (pronome sujeito).
    "nos" após verbo permanece sem acento (pronome oblíquo: "ele nos ajudou").

    Exemplos:
      "Nos vamos ao mercado"  → "Nós vamos ao mercado"  ✓
      "ele nos ajudou"        → "ele nos ajudou"         ✓ (sem correção)
    """
    if word != "nos":
        return None

    if flags.get("sentence_start") or not ctx:
        return AnalysisResult(corrected_word="nós")

    return None


# ─── Regra 6: Faça (imperativo/subjuntivo de fazer) ──────────────────────────

_SUBJUNTIVO_TRIGGERS = {
    "que", "para", "embora", "quando", "como", "enquanto",
    "antes", "depois", "caso", "se", "oxala", "oxalá",
}

def _check_faca(word: str, ctx: list, flags: dict) -> Optional[AnalysisResult]:
    """
    "faca" → "faça" em contexto verbal (imperativo ou subjuntivo).
    Evita corrigir "faca" = utensílio de cozinha.

    Exemplos:
      "Faca isso agora"  → "Faça isso agora"  (início de frase = imperativo)
      "espero que faca"  → "espero que faça"  (após "que" = subjuntivo)
      "comprei uma faca" → "comprei uma faca"  ✓ (sem correção — substantivo)
    """
    if word != "faca":
        return None

    if flags.get("sentence_start") or not ctx:
        return AnalysisResult(corrected_word="faça")

    if ctx[-1] in _SUBJUNTIVO_TRIGGERS:
        return AnalysisResult(corrected_word="faça")

    return None
