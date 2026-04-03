# Tildi — Contexto para IA

## Propósito
Aplicação Python de background que auto-corrige acentuação de palavras digitadas em teclado US QWERTY para o português brasileiro. Roda invisível na bandeja do sistema; sem janela principal.

## Estrutura do Projeto
```
Corretor/
├── tildi/
│   ├── main.py             # Ponto de entrada — orquestra tudo
│   ├── app_state.py        # AppState (dataclass compartilhada entre threads)
│   ├── listener.py         # pynput listener + buffer de palavra + janela de contexto
│   ├── corrector.py        # Orquestrador: context_analyzer → dictionary → keyboard_sim
│   ├── keyboard_sim.py     # Simula Backspace + redigitação
│   ├── context_analyzer.py # Regras contextuais (crase, há/a, por que/porque)
│   ├── dictionary.py       # ~200 correções estáticas sem ambiguidade
│   ├── tray.py             # pystray: ícone T~ na bandeja
│   ├── popup.py            # tkinter: popup "Você quis dizer X?"
│   ├── config.py           # ~/.config/tildi/config.json
│   └── autostart.py        # LaunchAgent/Registry/.desktop
├── assets/
│   └── icon.py             # Gera PIL Image 64×64 (T branco + til, fundo verde)
├── tildi.spec              # PyInstaller
└── requirements.txt
```

## Invariantes Críticas

1. **Flag `suppressing`** (`app_state.py:AppState.suppressing`)
   - Deve ser `True` durante toda a simulação de teclado em `keyboard_sim.py`
   - O listener (`listener.py:_on_press`) retorna imediatamente se `suppressing=True`
   - **Nunca** remover esta checagem — causaria loop infinito de correções

2. **pystray na main thread (macOS)**
   - No macOS, AppKit requer que o NSStatusBar rode na main thread
   - Usamos `icon.run_detached()` (pystray ≥ 0.19) para liberar a main thread
   - A main thread fica livre para processar popups tkinter via `popup_queue`

3. **tkinter na main thread**
   - O popup tkinter (`popup.py`) DEVE ser criado e destruído na main thread
   - Por isso o main loop em `main.py` lê da `popup_queue` e chama `popup.ask_user()` diretamente

4. **Dicionário (`dictionary.py`)**
   - Chaves: sempre minúsculas, sem acentos
   - Valores: forma correta com acentos
   - Entradas onde `key == value.lower()` são filtradas na carga do módulo

5. **Análise contextual (`context_analyzer.py`)**
   - `analyze()` tem precedência sobre o dicionário estático em `corrector.py`
   - Resultados retroativos (`AnalysisResult.is_retroactive=True`) modificam a palavra ANTERIOR no contexto
   - `keyboard_sim.apply_correction_retroactive()` cuida do cálculo correto de backspaces

## Fluxo de Correção (AUTO)
```
[Space] → listener._commit_word()
        → corrector.check_and_correct()
          → context_analyzer.analyze()   (se context_analysis=True)
          → dictionary.CORRECTIONS.get() (fallback)
          → keyboard_sim.apply_correction()
            → suppressing=True
            → N×Backspace + controller.type(corrected + " ")
            → suppressing=False
```

## Fluxo de Correção (PERMISSION)
```
[Space] → ... → popup_queue.put(request)
main loop → popup.ask_user(request, app_state)
           → se YES: corrector.apply_request()
                    → keyboard_sim.apply_correction()
```

## Configuração
Arquivo: `~/.config/tildi/config.json`
```json
{
  "enabled": true,
  "mode": "AUTO",
  "autostart": false,
  "context_analysis": true,
  "popup_timeout_ms": 3000,
  "min_word_length": 3,
  "version": "1.0.0"
}
```

## Plataformas
| OS | Acessibilidade | Autostart |
|---|---|---|
| macOS | Sistema > Privacidade > Acessibilidade | LaunchAgent plist |
| Windows | Não necessária | Registro HKCU |
| Linux | Não necessária (X11) | ~/.config/autostart/.desktop |

## Gerar Executável
```bash
pip install pyinstaller
pyinstaller tildi.spec
# saída em dist/Tildi/ (macOS/Linux) ou dist/Tildi.exe (Windows)
```

## Limitações Conhecidas
- Modo PERMISSION: se o usuário continuar digitando após o espaço, os backspaces podem apagar texto extra
- Teclas de seta: limpam o buffer (sem correção para essa palavra)
- Paste (Ctrl+V): não dispara listener de caractere individual — sem correção automática
- Linux Wayland: pynput tem suporte limitado; use X11
