"""
Estado compartilhado entre todos os módulos do Tildi.
Centraliza flags de controle e configuração em tempo de execução.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field


@dataclass
class AppState:
    """Estado mutable compartilhado entre threads."""

    # Config carregada do disco (dict plain)
    config: dict = field(default_factory=dict)

    # Master switch: se False, o listener ignora tudo
    enabled: bool = True

    # True enquanto keyboard_sim está simulando teclas.
    # O listener DEVE ignorar todos os eventos quando suppressing=True.
    suppressing: bool = False

    # Lock para operações que precisam de exclusão mútua
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # ─── Propriedades derivadas de config ────────────────────────────────────

    @property
    def mode(self) -> str:
        return self.config.get("mode", "AUTO")

    @property
    def context_analysis(self) -> bool:
        return self.config.get("context_analysis", True)

    # ─── Sincronização config ↔ enabled ──────────────────────────────────────

    def sync_from_config(self) -> None:
        """Atualiza enabled a partir do campo config."""
        self.enabled = self.config.get("enabled", True)
