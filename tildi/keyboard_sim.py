"""
Simulação de teclado para aplicar correções.

No macOS o pynput usa um event tap ATIVO: o callback dispara ANTES do evento
disparador (espaço) ser entregue ao app de destino. Por isso toda simulação
é executada em uma thread de background com um delay curto (TRIGGER_DELAY_S),
garantindo que o espaço já esteja no app quando os backspaces chegarem.

Fluxo:
  1. suppressing=True imediatamente (callback retorna rápido)
  2. Thread de background aguarda TRIGGER_DELAY_S
  3. Envia N Backspaces + digita a palavra correta + espaço
  4. suppressing=False
"""

import threading
import time

from pynput.keyboard import Controller, Key


_controller = Controller()

# Tempo de espera para garantir que o evento disparador foi entregue ao app.
# 60 ms é seguro mesmo em máquinas lentas e imperceptível para o usuário.
TRIGGER_DELAY_S = 0.06


def apply_correction(
    original_word: str,
    corrected_word: str,
    app_state,
) -> None:
    """
    Apaga `original_word` + espaço que o disparou, depois digita `corrected_word` + espaço.
    """
    app_state.suppressing = True

    def _do() -> None:
        try:
            time.sleep(TRIGGER_DELAY_S)
            _backspace(len(original_word) + 1)
            _type(corrected_word + " ")
        finally:
            app_state.suppressing = False

    threading.Thread(target=_do, daemon=True).start()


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
      → apaga " escola a" → digita "à escola "
    """
    app_state.suppressing = True

    def _do() -> None:
        try:
            time.sleep(TRIGGER_DELAY_S)
            # +1 espaço após cur_word  +  cur_word  +  +1 espaço após pre_word  +  pre_word
            total_backspaces = 1 + len(cur_word) + 1 + len(pre_word)
            _backspace(total_backspaces)
            _type(corrected_pre + " " + cur_word + " ")
        finally:
            app_state.suppressing = False

    threading.Thread(target=_do, daemon=True).start()


def _backspace(n: int) -> None:
    for _ in range(n):
        _controller.press(Key.backspace)
        _controller.release(Key.backspace)


def _type(text: str) -> None:
    """Digita texto Unicode usando pynput Controller."""
    _controller.type(text)
