"""
Listener global de teclado via pynput.

Mantém:
  - buffer      : lista de chars da palavra sendo digitada
  - context     : deque das últimas 10 palavras confirmadas
  - flags       : informações de contexto de pontuação/pergunta

Ao detectar espaço, chama corrector.check_and_correct().
"""

from __future__ import annotations

import queue
import threading
from collections import deque

from pynput import keyboard
from pynput.keyboard import Key

from tildi import corrector
from tildi.app_state import AppState

# Teclas que resetam o buffer E a janela de contexto (novo bloco de texto)
_SENTENCE_RESET_KEYS = {Key.enter, Key.tab, Key.esc}

# Teclas que resetam apenas o buffer (cursor se moveu dentro da frase)
_BUFFER_RESET_KEYS = {Key.up, Key.down, Key.left, Key.right, Key.home, Key.end,
                      Key.page_up, Key.page_down}

# Pontuação que marca fim de frase
_SENTENCE_ENDINGS = {".", "!", "?", "\n"}


class KeyboardListener:
    def __init__(self, app_state: AppState, popup_queue: queue.Queue) -> None:
        self._state = app_state
        self._popup_queue = popup_queue

        self._buffer: list[str] = []
        self._context: deque[str] = deque(maxlen=10)
        self._flags: dict = {
            "is_question": False,   # última frase terminou com "?"
            "sentence_start": True, # próxima palavra é início de frase
            "last_punct": "",
        }
        self._listener: keyboard.Listener | None = None
        self._lock = threading.Lock()

    # ─── Ciclo de vida ────────────────────────────────────────────────────────

    def start(self) -> None:
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=None,
        )
        self._listener.daemon = True
        self._listener.start()

    def stop(self) -> None:
        if self._listener:
            self._listener.stop()

    # ─── Callback principal ───────────────────────────────────────────────────

    def _on_press(self, key) -> None:
        # Ignora eventos gerados pelo próprio keyboard_sim
        if self._state.suppressing:
            return

        with self._lock:
            self._handle_key(key)

    def _handle_key(self, key) -> None:
        state = self._state

        # ── Tecla Espaço ──────────────────────────────────────────────────────
        if key == Key.space:
            self._commit_word()
            return

        # ── Backspace ─────────────────────────────────────────────────────────
        if key == Key.backspace:
            if self._buffer:
                self._buffer.pop()
            return

        # ── Reset completo (novo bloco de texto) ──────────────────────────────
        if key in _SENTENCE_RESET_KEYS:
            self._buffer.clear()
            self._context.clear()
            self._flags["sentence_start"] = True
            return

        # ── Reset do buffer (cursor moveu) ────────────────────────────────────
        if key in _BUFFER_RESET_KEYS:
            self._buffer.clear()
            return

        # ── Caractere normal ──────────────────────────────────────────────────
        try:
            char = key.char
        except AttributeError:
            # Tecla especial sem char (Shift, Ctrl, etc.)
            return

        if char is None:
            return

        # Pontuação de fim de frase → atualiza flags, limpa buffer
        if char in _SENTENCE_ENDINGS:
            self._update_sentence_flags(char)
            self._buffer.clear()
            return

        # Caracteres alfanuméricos e apóstrofo/hífen → acumula no buffer
        if char.isalpha() or char in ("'", "-"):
            self._buffer.append(char)
        else:
            # Qualquer outro char (número, pontuação não-final) = fronteira de palavra
            # Não comita a palavra (sem espaço = sem correção), apenas limpa o buffer
            self._buffer.clear()

    # ─── Comitar palavra ─────────────────────────────────────────────────────

    def _commit_word(self) -> None:
        """Extrai a palavra do buffer e aciona o corrector."""
        original_word = "".join(self._buffer)   # preserva maiúsculas/minúsculas
        word = original_word.lower()             # versão minúscula para lookup
        self._buffer.clear()

        if not word:
            return

        # Chama o corrector ANTES de adicionar ao contexto.
        # context_analyzer.analyze() espera o contexto SEM a palavra atual:
        # ex.: ctx=["vou","a"] + word="padaria" → detecta crase corretamente.
        corrector.check_and_correct(
            word=word,
            original_word=original_word,
            context=self._context,
            flags=self._flags.copy(),
            app_state=self._state,
            popup_queue=self._popup_queue,
        )

        # Adiciona ao contexto APÓS a verificação
        self._context.append(word)
        self._flags["sentence_start"] = False

    # ─── Flags de pontuação ───────────────────────────────────────────────────

    def _update_sentence_flags(self, char: str) -> None:
        self._flags["last_punct"] = char
        self._flags["is_question"] = (char == "?")
        self._flags["sentence_start"] = True
        # Limpa o contexto ao final da frase (novo período)
        self._context.clear()
