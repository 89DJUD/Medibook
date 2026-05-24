FROM python:3.11-slim

# Évite les fichiers .pyc et bufferisation stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Dépendances système : gcc + libpq-dev pour psycopg2 (PostgreSQL)
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Installer les dépendances Python en premier (cache Docker optimal)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code source
COPY . .

# Convertir CRLF→LF (Windows→Linux) + rendre exécutable
# sed 's/\r$//' supprime les \r sans installer de paquet supplémentaire
RUN sed -i 's/\r$//' /app/entrypoint.sh && chmod +x /app/entrypoint.sh

EXPOSE 8000

# L'entrypoint gère : attente DB → migrate → collectstatic → seed → gunicorn
ENTRYPOINT ["/app/entrypoint.sh"]
