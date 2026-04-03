"""
Gerenciamento de configuração persistente do Tildi.
Arquivo: ~/.config/tildi/config.json
"""

import json
import os
import pathlib
import tempfile

CONFIG_DIR = pathlib.Path.home() / ".config" / "tildi"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULTS: dict = {
    "enabled": True,
    "mode": "AUTO",          # "AUTO" | "PERMISSION"
    "autostart": False,
    "context_analysis": True,
    "popup_timeout_ms": 3000,
    "min_word_length": 3,
    "version": "1.0.0",
}


def load_config() -> dict:
    """Carrega configuração do disco, preenchendo valores faltantes com defaults."""
    if not CONFIG_FILE.exists():
        save_config(DEFAULTS.copy())
        return DEFAULTS.copy()

    try:
        with CONFIG_FILE.open(encoding="utf-8") as f:
            data = json.load(f)
        # Merge: garante que novas chaves adicionadas em versões futuras existam
        merged = DEFAULTS.copy()
        merged.update(data)
        return merged
    except (json.JSONDecodeError, OSError):
        return DEFAULTS.copy()


def save_config(data: dict) -> None:
    """Salva configuração em disco de forma atômica."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    # Escrita atômica: escreve em .tmp, depois substitui
    fd, tmp_path = tempfile.mkstemp(dir=CONFIG_DIR, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, CONFIG_FILE)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
