#!/bin/bash
# ARK ASA - Client Configuration Manager (CCM) - Linux-Start
# Arbeitsverzeichnis auf das Skriptverzeichnis setzen (unabhaengig vom Aufrufort)
cd "$(dirname "$0")" || exit 1

if [ -f ./.venv/bin/activate ]; then
    . ./.venv/bin/activate
fi

python3 ./ccm.py &
exit 0
