# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec para o Tildi
# Uso:
#   macOS/Linux : pyinstaller tildi.spec
#   Windows     : pyinstaller tildi.spec
#
# Saída:
#   dist/Tildi/     (macOS/Linux — onedir)
#   dist/Tildi.exe  (Windows    — onefile)

import sys

block_cipher = None

a = Analysis(
    ["tildi/main.py"],
    pathex=["."],
    binaries=[],
    datas=[
        ("assets", "assets"),
    ],
    hiddenimports=[
        "pynput.keyboard",
        "pynput.mouse",
        "pynput._util",
        "pystray._darwin",
        "pystray._win32",
        "pystray._xorg",
        "PIL._tkinter_finder",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

if sys.platform == "win32":
    # Windows: executável único sem console
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        name="Tildi",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
        disable_windowed_traceback=False,
        # icon="assets/tildi.ico",   # descomente quando tiver o .ico
    )
else:
    # macOS / Linux: diretório (mais compatível com pynput + Quartz)
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="Tildi",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name="Tildi",
    )

    if sys.platform == "darwin":
        # Gera também o bundle .app para macOS
        app = BUNDLE(
            coll,
            name="Tildi.app",
            icon=None,   # substitua por "assets/tildi.icns" quando disponível
            bundle_identifier="com.eduardooliveira.tildi",
            info_plist={
                "NSAccessibilityUsageDescription":
                    "O Tildi precisa de acesso à Acessibilidade para monitorar "
                    "e corrigir acentuação enquanto você digita.",
                "LSUIElement": True,          # app de background (sem Dock)
                "NSPrincipalClass": "NSApplication",
            },
        )
