"""
Popup de permissão para o modo PERMISSION.
Exibe uma janela pequeena e topmost perguntando ao usuário se deseja aplicar
a correção sugerida. Auto-fecha após popup_timeout_ms milissegundos.

IMPORTANTE: deve ser chamado a partir da main thread (tkinter + macOS).
"""

from __future__ import annotations

try:
    import tkinter as tk
    _TKINTER_AVAILABLE = True
except ModuleNotFoundError:
    _TKINTER_AVAILABLE = False
    print(
        "[Tildi] AVISO: tkinter não encontrado. O modo Permissão não estará disponível.\n"
        "  Para instalar no macOS (Homebrew): brew install python-tk@3.13\n"
        "  Depois reinicie o Tildi."
    )

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tildi.app_state import AppState


def ask_user(request: dict, app_state: "AppState") -> None:
    """
    Exibe o popup e, se o usuário confirmar, aplica a correção.
    Chamado pelo main loop a partir da main thread.
    Se tkinter não estiver disponível, aplica a correção diretamente (modo AUTO forçado).
    """
    from tildi import corrector  # import tardio para evitar circular

    if not _TKINTER_AVAILABLE:
        corrector.apply_request(request, app_state)
        return

    timeout_ms = app_state.config.get("popup_timeout_ms", 3000)
    display = request.get("display", request.get("corrected_word", ""))

    confirmed = _show_dialog(display, timeout_ms)
    if confirmed:
        corrector.apply_request(request, app_state)


def _show_dialog(suggestion: str, timeout_ms: int) -> bool:
    """
    Cria e executa a janela tkinter.
    Retorna True se o usuário clicou em Sim, False caso contrário ou timeout.
    """
    result = [False]

    root = tk.Tk()
    root.withdraw()  # oculta janela principal

    win = tk.Toplevel(root)
    win.title("Tildi")
    win.resizable(False, False)
    win.attributes("-topmost", True)

    # ─── Remove bordas de maximizar/minimizar (aparência limpa) ──────────────
    try:
        win.attributes("-toolwindow", True)   # Windows
    except tk.TclError:
        pass

    # ─── Layout ──────────────────────────────────────────────────────────────
    frame = tk.Frame(win, padx=16, pady=12, bg="#2b2b2b")
    frame.pack(fill="both", expand=True)

    label = tk.Label(
        frame,
        text=f'Você quis dizer  "{suggestion}" ?',
        font=("Segoe UI", 11) if _is_windows() else ("SF Pro Text", 12),
        fg="#ffffff",
        bg="#2b2b2b",
        wraplength=320,
    )
    label.pack(pady=(0, 10))

    btn_frame = tk.Frame(frame, bg="#2b2b2b")
    btn_frame.pack()

    def on_yes():
        result[0] = True
        _close(win, root)

    def on_no():
        _close(win, root)

    btn_yes = tk.Button(
        btn_frame,
        text="Sim  ✓",
        command=on_yes,
        width=8,
        bg="#1a7a1a",
        fg="white",
        relief="flat",
        font=("Segoe UI", 10) if _is_windows() else ("SF Pro Text", 11),
        cursor="hand2",
    )
    btn_yes.pack(side="left", padx=(0, 8))

    btn_no = tk.Button(
        btn_frame,
        text="Não  ✗",
        command=on_no,
        width=8,
        bg="#555555",
        fg="white",
        relief="flat",
        font=("Segoe UI", 10) if _is_windows() else ("SF Pro Text", 11),
        cursor="hand2",
    )
    btn_no.pack(side="left")

    # ─── Centraliza na tela ───────────────────────────────────────────────────
    win.update_idletasks()
    w = win.winfo_reqwidth()
    h = win.winfo_reqheight()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw - w) // 2
    y = sh - h - 80     # posiciona perto da barra de tarefas
    win.geometry(f"+{x}+{y}")

    # ─── Auto-fecha após timeout ─────────────────────────────────────────────
    timer_id = win.after(timeout_ms, lambda: _close(win, root))

    win.protocol("WM_DELETE_WINDOW", lambda: _close(win, root))
    win.focus_force()

    root.mainloop()
    return result[0]


def _close(win: tk.Toplevel, root: tk.Tk) -> None:
    try:
        win.destroy()
    except Exception:
        pass
    try:
        root.destroy()
    except Exception:
        pass


def show_add_word_dialog() -> None:
    """
    Abre um formulário para o usuário adicionar uma palavra ao dicionário.
    Pode ser chamado de qualquer thread (cria seu próprio loop tkinter).
    Se tkinter não estiver disponível, imprime aviso no console.
    """
    if not _TKINTER_AVAILABLE:
        print(
            "[Tildi] Adicionar palavra requer tkinter.\n"
            "  macOS (Homebrew): brew install python-tk@3.13"
        )
        return
    _show_add_word_form()


def _show_add_word_form() -> None:
    from tildi import dictionary

    font_label = ("Segoe UI", 10) if _is_windows() else ("SF Pro Text", 11)
    font_entry = ("Segoe UI", 11) if _is_windows() else ("SF Pro Text", 12)
    BG = "#2b2b2b"
    FG = "#ffffff"
    FG_HINT = "#aaaaaa"

    root = tk.Tk()
    root.withdraw()

    win = tk.Toplevel(root)
    win.title("Tildi — Adicionar palavra")
    win.resizable(False, False)
    win.attributes("-topmost", True)
    try:
        win.attributes("-toolwindow", True)
    except tk.TclError:
        pass

    frame = tk.Frame(win, padx=18, pady=14, bg=BG)
    frame.pack(fill="both", expand=True)

    def _lbl(text):
        tk.Label(frame, text=text, font=font_label, fg=FG_HINT, bg=BG,
                 anchor="w").pack(fill="x", pady=(6, 1))

    _lbl("Palavra digitada (sem acento):")
    entry_orig = tk.Entry(frame, font=font_entry, width=28,
                          bg="#3c3c3c", fg=FG, insertbackground=FG,
                          relief="flat", bd=4)
    entry_orig.pack(fill="x")
    entry_orig.focus_set()

    _lbl("Forma correta (com acento):")
    entry_corr = tk.Entry(frame, font=font_entry, width=28,
                          bg="#3c3c3c", fg=FG, insertbackground=FG,
                          relief="flat", bd=4)
    entry_corr.pack(fill="x")

    msg_var = tk.StringVar()
    msg_label = tk.Label(frame, textvariable=msg_var, font=font_label,
                         fg="#55cc55", bg=BG)
    msg_label.pack(pady=(6, 0))

    def on_add():
        orig = entry_orig.get().strip()
        corr = entry_corr.get().strip()
        if not orig or not corr:
            msg_var.set("Preencha os dois campos.")
            msg_label.config(fg="#cc5555")
            return
        if orig.lower() == corr.lower():
            msg_var.set("As formas são idênticas.")
            msg_label.config(fg="#cc5555")
            return
        ok = dictionary.add_user_word(orig, corr)
        if ok:
            msg_var.set(f'"{orig}" → "{corr}" adicionado!')
            msg_label.config(fg="#55cc55")
            entry_orig.delete(0, "end")
            entry_corr.delete(0, "end")
            entry_orig.focus_set()
        else:
            msg_var.set("Entrada inválida.")
            msg_label.config(fg="#cc5555")

    def on_close():
        _close(win, root)

    btn_frame = tk.Frame(frame, bg=BG)
    btn_frame.pack(pady=(10, 0))

    tk.Button(
        btn_frame, text="Adicionar  ✓", command=on_add,
        width=12, bg="#1a7a1a", fg=FG, relief="flat",
        font=font_label, cursor="hand2",
    ).pack(side="left", padx=(0, 8))

    tk.Button(
        btn_frame, text="Fechar", command=on_close,
        width=8, bg="#555555", fg=FG, relief="flat",
        font=font_label, cursor="hand2",
    ).pack(side="left")

    # Centraliza na tela
    win.update_idletasks()
    w = win.winfo_reqwidth()
    h = win.winfo_reqheight()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    win.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    win.protocol("WM_DELETE_WINDOW", on_close)
    # Enter confirma, Escape fecha
    win.bind("<Return>", lambda _: on_add())
    win.bind("<Escape>", lambda _: on_close())

    root.mainloop()


def _is_windows() -> bool:
    import sys
    return sys.platform == "win32"
