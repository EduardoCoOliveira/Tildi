"""
Ícone na bandeja do sistema via pystray.

Menu:
  ✓ Ativado            ← toggle ativa/desativa
  ─────────────────
    Modo
      ● Automático     ← radio
        Permissão
  ─────────────────
  ✓ Análise Contextual ← toggle
  ─────────────────
    Iniciar com o sistema ← toggle
  ─────────────────
    Sair
"""

from __future__ import annotations

import sys
import threading
from typing import Callable

import pystray
from pystray import MenuItem as Item, Menu

from tildi import config as cfg_module
from tildi import autostart, popup
from tildi.app_state import AppState


def create_tray(app_state: AppState, stop_callback: Callable) -> pystray.Icon:
    """Cria e retorna o objeto pystray.Icon (sem iniciar o loop)."""

    from assets.icon import create_icon
    icon_image = create_icon(64)

    def _save(key: str, value) -> None:
        app_state.config[key] = value
        cfg_module.save_config(app_state.config)

    # ─── Callbacks ────────────────────────────────────────────────────────────

    def on_toggle_enabled(icon, item):
        new_val = not app_state.config.get("enabled", True)
        app_state.enabled = new_val
        _save("enabled", new_val)
        icon.update_menu()

    def on_set_auto(icon, item):
        _save("mode", "AUTO")
        icon.update_menu()

    def on_set_permission(icon, item):
        _save("mode", "PERMISSION")
        icon.update_menu()

    def on_toggle_context(icon, item):
        new_val = not app_state.config.get("context_analysis", True)
        _save("context_analysis", new_val)
        icon.update_menu()

    def on_toggle_autostart(icon, item):
        current = app_state.config.get("autostart", False)
        new_val = not current
        if new_val:
            autostart.enable_autostart()
        else:
            autostart.disable_autostart()
        _save("autostart", new_val)
        icon.update_menu()

    def on_add_word(icon, item):
        threading.Thread(target=popup.show_add_word_dialog, daemon=True).start()

    def on_quit(icon, item):
        stop_callback()
        icon.stop()

    # ─── Checagem de estado para itens checkable ──────────────────────────────

    def is_enabled(item):
        return app_state.config.get("enabled", True)

    def is_auto(item):
        return app_state.config.get("mode", "AUTO") == "AUTO"

    def is_permission(item):
        return app_state.config.get("mode", "AUTO") == "PERMISSION"

    def is_context(item):
        return app_state.config.get("context_analysis", True)

    def is_autostart(item):
        return app_state.config.get("autostart", False)

    # ─── Montagem do menu ─────────────────────────────────────────────────────

    menu = Menu(
        Item("Ativado", on_toggle_enabled, checked=is_enabled),
        Menu.SEPARATOR,
        Item(
            "Modo",
            Menu(
                Item("Automático", on_set_auto, checked=is_auto, radio=True),
                Item("Permissão",  on_set_permission, checked=is_permission, radio=True),
            ),
        ),
        Menu.SEPARATOR,
        Item("Análise Contextual", on_toggle_context, checked=is_context),
        Menu.SEPARATOR,
        Item("Iniciar com o sistema", on_toggle_autostart, checked=is_autostart),
        Menu.SEPARATOR,
        Item("Adicionar palavra...", on_add_word),
        Menu.SEPARATOR,
        Item("Sair", on_quit),
    )

    icon = pystray.Icon(
        name="Tildi",
        icon=icon_image,
        title="Tildi — Auto-corretor",
        menu=menu,
    )
    return icon
