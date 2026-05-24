#!/bin/sh
# =============================================================================
# entrypoint.sh — Démarrage du conteneur Django MediBook
# =============================================================================
set -e

echo "============================================"
echo "  MediBook — Démarrage du conteneur Django  "
echo "============================================"

# ── 1. Attendre que PostgreSQL soit prêt ────────────────────────────────────
echo "[1/5] Attente de PostgreSQL..."
MAX_RETRIES=30
RETRIES=0

until python << 'PYEOF'
import psycopg2, os, sys
try:
    psycopg2.connect(
        dbname=os.environ.get('DB_NAME', 'medibook_db'),
        user=os.environ.get('DB_USER', 'medibook_user'),
        password=os.environ.get('DB_PASSWORD', ''),
        host=os.environ.get('DB_HOST', 'db'),
        port=os.environ.get('DB_PORT', '5432'),
    )
    sys.exit(0)
except Exception as e:
    sys.exit(1)
PYEOF
do
    RETRIES=$((RETRIES + 1))
    if [ "$RETRIES" -ge "$MAX_RETRIES" ]; then
        echo "ERREUR : PostgreSQL n'est pas disponible après ${MAX_RETRIES} tentatives. Abandon."
        exit 1
    fi
    echo "  PostgreSQL non disponible — nouvelle tentative dans 2s... ($RETRIES/$MAX_RETRIES)"
    sleep 2
done
echo "  ✓ PostgreSQL disponible."

# ── 2. Appliquer les migrations ──────────────────────────────────────────────
echo "[2/5] Application des migrations..."
python manage.py migrate --noinput
echo "  ✓ Migrations appliquées."

# ── 3. Collecter les fichiers statiques ─────────────────────────────────────
echo "[3/5] Collecte des fichiers statiques..."
python manage.py collectstatic --noinput --clear
echo "  ✓ Fichiers statiques collectés."

# ── 4. Charger les données de démo (optionnel) ──────────────────────────────
if [ "${LOAD_DEMO_DATA}" = "true" ]; then
    echo "[4/5] Chargement des données de démo..."
    python seed_data.py
    echo "  ✓ Données de démo chargées."
else
    echo "[4/5] Données de démo ignorées (LOAD_DEMO_DATA != true)."
fi

# ── 5. Démarrer Gunicorn ─────────────────────────────────────────────────────
echo "[5/5] Démarrage de Gunicorn..."
echo "============================================"
exec gunicorn medibook.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers ${GUNICORN_WORKERS:-3} \
    --timeout ${GUNICORN_TIMEOUT:-120} \
    --access-logfile - \
    --error-logfile -
