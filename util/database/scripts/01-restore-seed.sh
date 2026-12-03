#!/bin/bash
set -e

echo "==> Restaurando seed do banco..."

SEED_FILE="/seed/aprova-app-seed.dump"

if [ ! -f "$SEED_FILE" ]; then
    echo "Arquivo de seed nao encontrado: $SEED_FILE"
    exit 0
fi

pg_restore \
    --username="$POSTGRES_USER" \
    --dbname="$POSTGRES_DB" \
    --clean \
    --if-exists \
    --no-owner \
    --no-privileges \
    --verbose \
    "$SEED_FILE"

echo "==> Seed restaurado com sucesso."
