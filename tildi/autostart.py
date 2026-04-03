r"""
Registro de inicialização automática com o sistema operacional.

  macOS  → LaunchAgent plist em ~/Library/LaunchAgents/
  Windows → Chave no registro HKCU\...\Run
  Linux   → Arquivo .desktop em ~/.config/autostart/
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys


def enable_autostart(executable: str | None = None) -> None:
    """Registra o Tildi para iniciar com o sistema."""
    exe = executable or _get_executable()
    if sys.platform == "darwin":
        _macos_enable(exe)
    elif sys.platform == "win32":
        _windows_enable(exe)
    else:
        _linux_enable(exe)


def disable_autostart() -> None:
    """Remove o registro de inicialização automática."""
    if sys.platform == "darwin":
        _macos_disable()
    elif sys.platform == "win32":
        _windows_disable()
    else:
        _linux_disable()


def is_autostart_enabled() -> bool:
    """Verifica se o autostart está atualmente registrado no OS."""
    if sys.platform == "darwin":
        return _macos_plist_path().exists()
    elif sys.platform == "win32":
        return _windows_check()
    else:
        return _linux_desktop_path().exists()


# ─── macOS ────────────────────────────────────────────────────────────────────

def _macos_plist_path() -> pathlib.Path:
    return pathlib.Path.home() / "Library" / "LaunchAgents" / "com.eduardooliveira.tildi.plist"


def _macos_enable(exe: str) -> None:
    plist = _macos_plist_path()
    plist.parent.mkdir(parents=True, exist_ok=True)

    content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.eduardooliveira.tildi</string>
    <key>ProgramArguments</key>
    <array>
        <string>{exe}</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
    <key>LimitLoadToSessionType</key>
    <string>Aqua</string>
    <key>StandardOutPath</key>
    <string>/tmp/tildi.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/tildi_err.log</string>
</dict>
</plist>
"""
    plist.write_text(content, encoding="utf-8")
    subprocess.run(["launchctl", "load", str(plist)], check=False)


def _macos_disable() -> None:
    plist = _macos_plist_path()
    if plist.exists():
        subprocess.run(["launchctl", "unload", str(plist)], check=False)
        plist.unlink(missing_ok=True)


# ─── Windows ─────────────────────────────────────────────────────────────────

_WIN_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_WIN_APP_NAME = "Tildi"


def _windows_enable(exe: str) -> None:
    import winreg
    key = winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, _WIN_REG_KEY, 0, winreg.KEY_SET_VALUE
    )
    winreg.SetValueEx(key, _WIN_APP_NAME, 0, winreg.REG_SZ, f'"{exe}"')
    winreg.CloseKey(key)


def _windows_disable() -> None:
    import winreg
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _WIN_REG_KEY, 0, winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, _WIN_APP_NAME)
        winreg.CloseKey(key)
    except FileNotFoundError:
        pass


def _windows_check() -> bool:
    import winreg
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _WIN_REG_KEY, 0, winreg.KEY_READ
        )
        winreg.QueryValueEx(key, _WIN_APP_NAME)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False


# ─── Linux ────────────────────────────────────────────────────────────────────

def _linux_desktop_path() -> pathlib.Path:
    return pathlib.Path.home() / ".config" / "autostart" / "tildi.desktop"


def _linux_enable(exe: str) -> None:
    desktop = _linux_desktop_path()
    desktop.parent.mkdir(parents=True, exist_ok=True)
    content = f"""[Desktop Entry]
Type=Application
Name=Tildi
Comment=Auto-corretor de acentuação para teclado US
Exec={exe}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
"""
    desktop.write_text(content, encoding="utf-8")


def _linux_disable() -> None:
    _linux_desktop_path().unlink(missing_ok=True)


# ─── Utilitário ───────────────────────────────────────────────────────────────

def _get_executable() -> str:
    """Retorna o caminho do executável atual (Python ou binário compilado)."""
    # Se foi compilado com PyInstaller, sys.frozen é True e sys.executable
    # aponta para o binário gerado.
    if getattr(sys, "frozen", False):
        return sys.executable

    # Caso contrário, usa "python main.py"
    main_py = pathlib.Path(__file__).parent / "main.py"
    return f"{sys.executable} {main_py}"
