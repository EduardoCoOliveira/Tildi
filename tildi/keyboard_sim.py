"""
Simulação de teclado para aplicar correções.

Fluxo:
  1. Seta suppressing=True (listener ignora eventos gerados aqui)
  2. Envia N Backspaces para apagar a palavra digitada + o espaço que disparou
  3. Digita a palavra correta + espaço
  4. Seta suppressing=False

Para correção retroativa (ex: crase — apaga "a escola" e redigita "à escola"):
  - Usar apply_correction_retroactive(pre_word, corrected_pre, cur_word)
"""

import time

from pynput.keyboard import Controller, Key


_controller = Controller()


def apply_correction(
    original_word: str,
    corrected_word: str,
    app_state,  # AppState — evita import circular
) -> None:
    """
    Apaga `original_word` + espaço que o disparou, depois digita `corrected_word` + espaço.
    """
    app_state.suppressing = True
    try:
        # +1 para o espaço que disparou a correção
        _backspace(len(original_word) + 1)
        _type(corrected_word + " ")
    finally:
        app_state.suppressing = False


def apply_correction_retroactive(
    pre_word: str,
    corrected_pre: str,
    cur_word: str,
    app_state,
) -> None:
    """
    Correção retroativa para casos como crase.
    Apaga: espaço_atual + cur_word + espaço_anterior + pre_word
    Redigita: corrected_pre + " " + cur_word + " "

    Exemplo: "vou a escola "
      pre_word      = "a"
      corrected_pre = "à"
      cur_word      = "escola"
      → apaga "escola " + "a " → digita "à escola "
    """
    app_state.suppressing = True
    try:
        # apaga: espaço do cur_word + cur_word + espaço do pre_word + pre_word
        total_backspaces = 1 + len(cur_word) + 1 + len(pre_word)
        _backspace(total_backspaces)
        _type(corrected_pre + " " + cur_word + " ")
    finally:
        app_state.suppressing = False


def _backspace(n: int) -> None:
    for _ in range(n):
        _controller.press(Key.backspace)
        _controller.release(Key.backspace)
        # Pausa mínima para evitar perda de eventos em apps lentos
        time.sleep(0.004)


def _type(text: str) -> None:
    """Digita texto Unicode usando pynput Controller."""
    _controller.type(text)
