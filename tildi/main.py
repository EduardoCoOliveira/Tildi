"""
Ponto de entrada do Tildi.

Arquitetura de threads:
  Main thread  → loop de popup (tkinter) + pystray via run_detached
  Thread 1     → pynput KeyboardListener (daemon)

O pystray precisa rodar na main thread no macOS (Cocoa/AppKit).
Como também precisamos do tkinter na main thread para os popups de PERMISSION,
usamos icon.run_detached() que libera a main thread enquanto mantém o tray ativo.
"""

import queue
import sys
import threading

# Garante que o diretório pai está no path quando rodado diretamente
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from tildi import config as cfg_module
from tildi.app_state import AppState
from tildi.listener import KeyboardListener
from tildi.tray import create_tray
from tildi import popup


def main() -> None:
    # ─── 1. Carrega configuração ──────────────────────────────────────────────
    app_state = AppState()
    app_state.config = cfg_module.load_config()
    app_state.sync_from_config()

    # ─── 2. Fila para pedidos de popup (modo PERMISSION) ──────────────────────
    popup_queue: queue.Queue = queue.Queue()

    # ─── 3. Stop event para encerramento limpo ────────────────────────────────
    stop_event = threading.Event()

    def stop_all():
        stop_event.set()

    # ─── 4. Listener de teclado (thread daemon) ───────────────────────────────
    listener = KeyboardListener(app_state, popup_queue)
    listener.start()

    # ─── 5. Ícone na bandeja ──────────────────────────────────────────────────
    icon = create_tray(app_state, stop_callback=stop_all)

    def _popup_loop():
        """Processa pedidos de popup até o stop_event ser sinalizado."""
        while not stop_event.is_set():
            try:
                request = popup_queue.get(timeout=0.15)
                popup.ask_user(request, app_state)
            except queue.Empty:
                pass

    if sys.platform == "darwin":
        # macOS: AppKit/NSStatusBar exige a main thread para icon.run().
        # Popups são processados em thread de background (modo Permissão
        # cai para AUTO automaticamente quando tkinter não está na main thread).
        threading.Thread(target=_popup_loop, daemon=True).start()
        icon.run()  # bloqueia a main thread — necessário no macOS
    else:
        # Linux / Windows: run_detached libera a main thread para os popups.
        icon.run_detached()
        _popup_loop()  # bloqueia a main thread até stop_event

    # ─── 7. Encerramento ──────────────────────────────────────────────────────
    listener.stop()
    try:
        icon.stop()
    except Exception:
        pass


if __name__ == "__main__":
    main()
