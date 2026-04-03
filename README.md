# Tildi ~

**Auto-corretor de acentuação para teclado US QWERTY → Português Brasileiro**

Você digita `entao` → Tildi corrige para `então`. Automaticamente, em qualquer janela.

---

## O que é o Tildi?

O Tildi é um programa de background para quem usa teclado norte-americano (US QWERTY) e escreve em português. Ele monitora o que você digita em tempo real e corrige palavras sem acento assim que você aperta espaço — sem atalhos, sem Alt+código, sem copiar e colar.

O nome vem do **til** (~), o acento mais característico do português.

---

## Funcionalidades

- **Correção automática** de ~200 palavras comuns (então, você, coração, ótimo, começar, etc.)
- **Análise contextual**: detecta crase (`vou a escola` → `vou à escola`), `há` vs `a` em expressões de tempo, `por que` vs `porque` em perguntas
- **Dois modos**: Automático (corrige na hora) ou Permissão (pergunta antes)
- **Bandeja do sistema**: roda em segundo plano sem janela, acessível pelo ícone **T~**
- **Inicialização automática** com o sistema (opcional)
- **Cross-platform**: macOS, Windows e Linux

---

## Instalação

### Pré-requisitos

- Python 3.10 ou superior
- pip

### Passos

```bash
# Clone o repositório
git clone https://github.com/EduardoCoOliveira/Tildi.git
cd Tildi

# (Recomendado) Crie um ambiente virtual
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

# Instale as dependências
pip install -r requirements.txt
```

### Executar

```bash
python tildi/main.py
```

O ícone **T~** aparecerá na bandeja do sistema.

---

## macOS — Permissão de Acessibilidade (obrigatório)

O pynput precisa de permissão para monitorar o teclado globalmente.

1. Abra **Ajustes do Sistema**
2. Vá em **Privacidade e Segurança → Acessibilidade**
3. Clique no **+** e adicione o seu terminal (Terminal, iTerm2) **ou** o Python

> Se você compilar o executável com PyInstaller, adicione `Tildi.app` em vez do Python.

---

## Gerar Executável (PyInstaller)

```bash
pip install pyinstaller

# macOS / Linux — gera dist/Tildi/
pyinstaller tildi.spec

# Windows — gera dist/Tildi.exe
pyinstaller tildi.spec
```

---

## Menu da Bandeja

Clique com o botão direito no ícone **T~**:

| Item | Descrição |
|---|---|
| ✓ Ativado | Liga/desliga todas as correções |
| Modo → Automático | Corrige imediatamente ao pressionar Espaço |
| Modo → Permissão | Pergunta antes de corrigir |
| ✓ Análise Contextual | Ativa regras gramaticais (crase, por que, há) |
| Iniciar com o sistema | Registra o Tildi no autostart do OS |
| Sair | Encerra o programa |

---

## Exemplos de Correção

### Dicionário estático
| Você digita | Tildi corrige para |
|---|---|
| `entao ` | `então ` |
| `nao ` | `não ` |
| `voce ` | `você ` |
| `tambem ` | `também ` |
| `coracao ` | `coração ` |
| `otimo ` | `ótimo ` |
| `numero ` | `número ` |
| `saude ` | `saúde ` |
| `comeco ` | `começo ` |
| `cabeca ` | `cabeça ` |

### Análise contextual
| Você digita | Tildi corrige para |
|---|---|
| `vou a escola ` | `vou à escola ` |
| `chego a praia ` | `chego à praia ` |
| `ha dois anos ` | `há dois anos ` |
| `ha tempo ` | `há tempo ` |
| `porque voce foi?` | `por que você foi?` _(início de pergunta)_ |

---

## Configuração

O arquivo de configuração fica em `~/.config/tildi/config.json`:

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

| Chave | Valores | Descrição |
|---|---|---|
| `enabled` | `true/false` | Liga/desliga o Tildi |
| `mode` | `"AUTO"` / `"PERMISSION"` | Modo de correção |
| `autostart` | `true/false` | Inicializar com o OS |
| `context_analysis` | `true/false` | Usar análise contextual |
| `popup_timeout_ms` | inteiro (ms) | Timeout do popup de permissão |
| `min_word_length` | inteiro | Ignora palavras menores que N letras |

---

## Limitações Conhecidas

- **Modo Permissão**: se você continuar digitando enquanto o popup está aberto, os backspaces podem apagar texto extra
- **Teclas de seta**: movem o cursor — o Tildi abandona a correção da palavra atual para evitar erros
- **Paste (Ctrl+V)**: não dispara o listener — sem correção automática em texto colado
- **Linux Wayland**: pynput tem suporte limitado; use sessão X11

---

## Dependências

```
pynput>=1.7.6     # Captura e simulação de teclado global
pystray>=0.19.5   # Ícone na bandeja do sistema
Pillow>=10.0.0    # Geração do ícone T~ programaticamente
pyinstaller>=6.0.0  # Geração de executável (opcional)
```

---

## Licença

MIT © Eduardo Oliveira
