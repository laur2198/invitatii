#!/usr/bin/env bash
# Restaurează un backup într-o bază NOUĂ (nu atinge baza curentă). Rulat de admin (sudo), manual.
#
#   sudo deploy/backup/restaurare.sh <prod|staging> <cheie-backup|ultimul> <fisier-cheie-privata-age>
#
# Cheia privată age vine din password manager, într-un fișier temporar (ex. /dev/shm/cheie.txt), și se
# șterge după (scriptul o șterge la final cu shred). Procedura completă: deploy/VPS-SETUP.md, pasul 12.
set -euo pipefail

INSTANTA="${1:?instanța: prod|staging}"
CHEIE_BACKUP="${2:?cheia backup-ului din R2 sau „ultimul”}"
CHEIE_AGE="${3:?fișierul cu cheia privată age}"
RADACINA="${FIORI_RADACINA:-/srv/fioriuniti}/$INSTANTA"
PY="$RADACINA/venv/bin/python"
R2="$RADACINA/app/deploy/backup/r2_backup.py"
CA_POSTGRES=(runuser -u postgres --)

[ -r "$CHEIE_AGE" ] || { echo "Nu pot citi cheia age: $CHEIE_AGE" >&2; exit 1; }
set -a
# shellcheck disable=SC1091
. "$RADACINA/.env"
set +a
PROPRIETAR=$("$PY" -c 'import os, urllib.parse as u; print(u.urlparse(os.environ["DATABASE_URL"]).username)')

if [ "$CHEIE_BACKUP" = "ultimul" ]; then
    CHEIE_BACKUP=$("$PY" "$R2" ultimul "postgres/$INSTANTA/")
fi
LUCRU=$(mktemp -d)
trap 'rm -rf "$LUCRU"; shred -u "$CHEIE_AGE" 2>/dev/null || true' EXIT
chmod 700 "$LUCRU"

echo "Descarc $CHEIE_BACKUP…"
"$PY" "$R2" descarca "$CHEIE_BACKUP" "$LUCRU/backup.dump.age"
age --decrypt --identity "$CHEIE_AGE" -o "$LUCRU/backup.dump" "$LUCRU/backup.dump.age"
chown postgres "$LUCRU" "$LUCRU/backup.dump"

DB_NOU="fioriuniti_${INSTANTA}_restaurare_$(date -u +%Y%m%d%H%M)"
"${CA_POSTGRES[@]}" createdb --owner="$PROPRIETAR" "$DB_NOU"
"${CA_POSTGRES[@]}" pg_restore --no-owner --role="$PROPRIETAR" --exit-on-error --dbname="$DB_NOU" "$LUCRU/backup.dump"

MIGRATII=$("${CA_POSTGRES[@]}" psql -tAq -d "$DB_NOU" -c "select count(*) from django_migrations")
INVITATII=$("${CA_POSTGRES[@]}" psql -tAq -d "$DB_NOU" -c "select count(*) from core_invitatie")
UTILIZATORI=$("${CA_POSTGRES[@]}" psql -tAq -d "$DB_NOU" -c "select count(*) from auth_user")
cat <<RAPORT
Restaurat în baza NOUĂ: $DB_NOU
  migrații: $MIGRATII · invitații: $INVITATII · utilizatori: $UTILIZATORI
Baza curentă NU a fost atinsă. Pentru a trece aplicația pe baza restaurată: deploy/VPS-SETUP.md, pasul 12.
Cheia age a fost ștearsă (shred).
RAPORT
