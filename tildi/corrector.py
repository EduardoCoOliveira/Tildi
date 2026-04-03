"""
Orquestrador de correção.

Prioridade:
  1. context_analyzer.analyze() — regras gramaticais com contexto
  2. dictionary.CORRECTIONS     — substituições estáticas sem ambiguidade
  3. Nenhuma correção

Em modo AUTO a correção é aplicada imediatamente (chamada síncrona).
Em modo PERMISSION a decisão é colocada na popup_queue para o main loop processar.
"""

from __future__ import annotations

import queue
from collections import deque
from typing import TYPE_CHECKING

from tildi import context_analyzer, dictionary, keyboard_sim

if TYPE_CHECKING:
    from tildi.app_state import AppState


def check_and_correct(
    word: str,
    original_word: str,
    context: deque,
    flags: dict,
    app_state: "AppState",
    popup_queue: queue.Queue,
) -> None:
    """
    Decide se `word` (lowercase) precisa de correção e age conforme o modo.
    `original_word` preserva a capitalização original para restauração.
    Chamado pelo listener a cada espaço pressionado.
    """
    if not app_state.enabled:
        return

    cfg = app_state.config
    if len(word) < cfg.get("min_word_length", 3):
        return

    # ─── 1. Análise contextual ────────────────────────────────────────────────
    result = None
    if cfg.get("context_analysis", True):
        result = context_analyzer.analyze(word, context, flags)

    # ─── 2. Dicionário estático ───────────────────────────────────────────────
    dict_correction: str | None = None
    if result is None:
        dict_correction = dictionary.CORRECTIONS.get(word.lower())

    # ─── Nada a corrigir ─────────────────────────────────────────────────────
    if result is None and dict_correction is None:
        return

    # ─── Monta o pedido de correção ───────────────────────────────────────────
    correction_request = _build_request(original_word, result, dict_correction)

    # ─── Aplica conforme o modo ──────────────────────────────────────────────
    if cfg.get("mode", "AUTO") == "AUTO":
        _apply(correction_request, app_state)
    else:
        # PERMISSION: coloca na fila para o main loop abrir o popup
        popup_queue.put(correction_request)


def _restore_case(original: str, corrected: str) -> str:
    """Preserva a capitalização da palavra original na versão corrigida."""
    if not original or not corrected:
        return corrected
    if original[0].isupper():
        return corrected[0].upper() + corrected[1:]
    return corrected


def _build_request(
    original_word: str,
    ctx_result,
    dict_correction: str | None,
) -> dict:
    """Monta um dicionário com os dados do pedido de correção."""
    if ctx_result is not None and ctx_result.is_retroactive:
        # Restaura case na palavra atual (a palavra anterior "a"→"à" não precisa)
        cur_corrected = _restore_case(original_word, ctx_result.corrected_word)
        return {
            "type": "retroactive",
            "original_word": original_word,
            "corrected_word": cur_corrected,
            "pre_word": ctx_result.pre_word,
            "corrected_pre": ctx_result.corrected_pre,
            "display": f"{ctx_result.corrected_pre} {cur_corrected}",
        }
    if ctx_result is not None:
        corrected = _restore_case(original_word, ctx_result.corrected_word)
        return {
            "type": "simple",
            "original_word": original_word,
            "corrected_word": corrected,
            "display": corrected,
        }
    corrected = _restore_case(original_word, dict_correction)
    return {
        "type": "simple",
        "original_word": original_word,
        "corrected_word": corrected,
        "display": corrected,
    }


def apply_request(request: dict, app_state: "AppState") -> None:
    """Aplica um pedido de correção (chamado pelo popup após confirmação)."""
    _apply(request, app_state)


def _apply(request: dict, app_state: "AppState") -> None:
    if request["type"] == "retroactive":
        keyboard_sim.apply_correction_retroactive(
            pre_word=request["pre_word"],
            corrected_pre=request["corrected_pre"],
            cur_word=request["original_word"],
            app_state=app_state,
        )
    else:
        keyboard_sim.apply_correction(
            original_word=request["original_word"],
            corrected_word=request["corrected_word"],
            app_state=app_state,
        )
