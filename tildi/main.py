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

    # run_detached() inicia o tray em background thread no Linux/Windows;
    # no macOS pode bloquear — usamos setup para chamar run_detached e liberar.
    def tray_setup(icon):
        icon.visible = True

    # Tenta run_detached (pystray >= 0.19); caso não exista, roda em thread separada
    try:
        icon.run_detached()
    except AttributeError:
        tray_thread = threading.Thread(target=icon.run, args=(tray_setup,), daemon=True)
        tray_thread.start()

    # ─── 6. Main loop: processa popups enquanto o app estiver rodando ─────────
    while not stop_event.is_set():
        try:
            request = popup_queue.get(timeout=0.15)
            # Processa popup na main thread (requisito do tkinter no macOS)
            popup.ask_user(request, app_state)
        except queue.Empty:
            pass

    # ─── 7. Encerramento ──────────────────────────────────────────────────────
    listener.stop()
    try:
        icon.stop()
    except Exception:
        pass


if __name__ == "__main__":
    main()
