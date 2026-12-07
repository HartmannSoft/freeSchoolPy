#!/usr/bin/env bash
# Erzeugt die Sperrdateien requirements/*.txt (feste Versionen + Prüfsummen)
# aus requirements/*.in neu. Danach: scripts/pruefen.sh
set -euo pipefail
cd "$(dirname "$0")/../requirements"
for eingabe in prod dev semgrep; do
  pip-compile --quiet --generate-hashes --allow-unsafe --strip-extras \
    --output-file "${eingabe}.txt" "${eingabe}.in"
done
echo "Sperrdateien aktualisiert."
