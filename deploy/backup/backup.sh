#!/usr/bin/env bash
# Backup zilnic: pg_dump → criptat cu age (cheia PUBLICĂ, BACKUP_AGE_DESTINATAR) → R2, retenție 14 zile.
# Cheia PRIVATĂ age NU stă pe server (deploy/CE_FACE_LAURENTIU.md): un server compromis nu poate citi
# backup-urile, iar fără cheia din password manager nici nu le poate restaura nimeni.
# Utilizare: backup.sh <prod|staging>   (rulat de fioriuniti-backup@<instanta>.timer, ca userul fiori)
set -euo pipefail

INSTANTA="${1:?Utilizare: backup.sh <prod|staging>}"
RADACINA="${FIORI_RADACINA:-/srv/fioriuniti}/$INSTANTA"
PY="$RADACINA/venv/bin/python"
R2="$RADACINA/app/deploy/backup/r2_backup.py"
: "${DATABASE_URL:?lipsește (din $RADACINA/.env)}"
: "${BACKUP_AGE_DESTINATAR:?lipsește cheia publică age (age1...)}"

umask 077
DATA=$(date -u +%Y%m%dT%H%M%SZ)
FISIER="$(mktemp -d)/fioriuniti-$INSTANTA-$DATA.dump.age"
trap 'rm -rf "$(dirname "$FISIER")"' EXIT

pg_dump --format=custom --no-owner --no-privileges --dbname="$DATABASE_URL" \
    | age --encrypt --recipient "$BACKUP_AGE_DESTINATAR" > "$FISIER"

MARIME=$(stat -c %s "$FISIER")
if [ "$MARIME" -lt 1024 ]; then
    echo "Backup suspect de mic ($MARIME octeți) — nu îl încarc." >&2
    exit 1
fi

"$PY" "$R2" incarca "$FISIER" "postgres/$INSTANTA/$(basename "$FISIER")"
"$PY" "$R2" curata "postgres/$INSTANTA/" --zile "${BACKUP_RETENTIE_ZILE:-14}"
echo "Backup $INSTANTA: $(basename "$FISIER") ($MARIME octeți) încărcat."
