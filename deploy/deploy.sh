#!/usr/bin/env bash
# Deploy pe VPS (rulat de admin, cu sudo):
#
#   sudo /srv/fioriuniti/prod/app/deploy/deploy.sh prod                # ultimul commit de pe main
#   sudo /srv/fioriuniti/staging/app/deploy/deploy.sh staging s3-design # un branch pe staging
#   sudo .../deploy.sh prod v1.0.3                                      # un tag
#
# Pași: git → pip → check --deploy → migrate → collectstatic → restart → /healthz/.
# Dacă /healthz/ nu răspunde 200, scriptul se oprește cu eroare și afișează comanda de revenire.
set -euo pipefail

INSTANTA="${1:?Utilizare: deploy.sh <prod|staging> [branch|tag]}"
REF="${2:-main}"
RADACINA="/srv/fioriuniti/$INSTANTA"
APP="$RADACINA/app"
VENV="$RADACINA/venv"
CA_FIORI=(runuser -u fiori --)
SERVICII=("fioriuniti-web@$INSTANTA" "fioriuniti-worker@$INSTANTA" "fioriuniti-beat@$INSTANTA")

[ "$(id -u)" -eq 0 ] || { echo "Rulează cu sudo." >&2; exit 1; }
[ -f "$RADACINA/.env" ] || { echo "Lipsește $RADACINA/.env" >&2; exit 1; }

cd "$APP"
ANTERIOR=$("${CA_FIORI[@]}" git rev-parse HEAD)
echo "[1/7] git: $REF (acum: ${ANTERIOR:0:8})"
"${CA_FIORI[@]}" git fetch --prune --tags origin
if "${CA_FIORI[@]}" git rev-parse -q --verify "refs/tags/$REF" >/dev/null; then
    TINTA="refs/tags/$REF"                       # tag
elif "${CA_FIORI[@]}" git rev-parse -q --verify "origin/$REF" >/dev/null; then
    TINTA="origin/$REF"                          # branch
else
    TINTA="$REF"                                 # commit (ex. revenirea la versiunea anterioară)
fi
"${CA_FIORI[@]}" git checkout -q --detach "$TINTA"
NOU=$("${CA_FIORI[@]}" git rev-parse --short HEAD)

# Setările citesc .env prin python-decouple din ENV_DIR (proiect/settings/base.py) — fără să-l parsăm aici.
SETARI=$(grep -E '^DJANGO_SETTINGS_MODULE=' "$RADACINA/.env" | cut -d= -f2)
manage() {
    "${CA_FIORI[@]}" env ENV_DIR="$RADACINA" DJANGO_SETTINGS_MODULE="${SETARI:-proiect.settings.prod}" \
        "$VENV/bin/python" manage.py "$@"
}

echo "[2/7] pip"
"${CA_FIORI[@]}" "$VENV/bin/pip" install --quiet --disable-pip-version-check -r requirements.txt
echo "[3/7] check --deploy"
manage check --deploy --fail-level WARNING
echo "[4/7] migrate"
manage migrate --noinput
echo "[5/7] collectstatic"
manage collectstatic --noinput --verbosity 0
echo "SENTRY_RELEASE=$NOU" > "$RADACINA/release.env"
chown fiori:fiori "$RADACINA/release.env"

echo "[6/7] restart: ${SERVICII[*]}"
systemctl restart "${SERVICII[@]}"

echo "[7/7] /healthz/"
PORT=$(grep -E '^GUNICORN_PORT=' "$RADACINA/.env" | cut -d= -f2)
HOST=$(grep -E '^ALLOWED_HOSTS=' "$RADACINA/.env" | cut -d= -f2 | cut -d, -f1)
for incercare in $(seq 1 15); do
    if curl -fsS --max-time 5 -H "Host: $HOST" "http://127.0.0.1:$PORT/healthz/" >/dev/null; then
        echo "OK: $INSTANTA rulează $NOU (înainte: ${ANTERIOR:0:8})."
        exit 0
    fi
    echo "  /healthz/ încă nu răspunde ($incercare/15)…"
    sleep 2
done

echo "EROARE: /healthz/ nu răspunde după deploy. Jurnal: journalctl -u fioriuniti-web@$INSTANTA -n 100" >&2
echo "Revenire la versiunea anterioară:  sudo $0 $INSTANTA ${ANTERIOR}" >&2
echo "(o migrație deja aplicată NU se anulează automat — verifică înainte de revenire)" >&2
exit 1
