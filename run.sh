#!/bin/bash
# Tildi — script de execução rápida
# Uso: ./run.sh
# Ou para rodar em background: ./run.sh &

cd "$(dirname "$0")"

# Ativa o venv se existir, caso contrário usa o Python do sistema
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
fi

python tildi/main.py
