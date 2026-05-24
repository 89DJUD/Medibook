# 🚀 Guide de Déploiement — MediBook

Ce guide couvre le déploiement complet de MediBook avec **Docker** et **PostgreSQL**.

---

## 📋 Pré-requis

| Outil | Version minimale | Vérification |
|-------|-----------------|--------------|
| Docker | 24+ | `docker --version` |
| Docker Compose | 2.x | `docker compose version` |
| Git | quelconque | `git --version` |

---

## 🗂️ Architecture Docker

```
┌─────────────────────────────────────────────┐
│               Machine hôte / VPS            │
│                                             │
│  ┌──────────┐    ┌──────────┐    ┌────────┐ │
│  │  nginx   │───▶│   web    │───▶│   db   │ │
│  │ :80      │    │ :8000    │    │ :5432  │ │
│  │ (proxy)  │    │(gunicorn)│    │(pgsql) │ │
│  └──────────┘    └──────────┘    └────────┘ │
│       │               │                     │
│  static/media    media_data           postgres_data
│  (volumes)       (volume)             (volume)      │
└─────────────────────────────────────────────┘
```

---

## ⚙️ Étape 1 — Configurer les variables d'environnement

```bash
# Copier le fichier exemple
cp .env.example .env

# Éditer le fichier .env
nano .env   # ou notepad .env sur Windows
```

Remplissez **obligatoirement** ces valeurs :

```env
# Générer une clé secrète Django :
# python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
SECRET_KEY=votre-cle-secrete-aleatoire-longue

DEBUG=False

ALLOWED_HOSTS=localhost,127.0.0.1,votre-domaine.com
CSRF_TRUSTED_ORIGINS=https://votre-domaine.com

DB_NAME=medibook_db
DB_USER=medibook_user
DB_PASSWORD=mot-de-passe-fort-unique
DB_HOST=db
DB_PORT=5432

# Charger les données de démo (true uniquement au premier lancement)
LOAD_DEMO_DATA=true
```

---

## 🐳 Étape 2 — Construire et démarrer les conteneurs

```bash
# Construire l'image Docker
docker compose build

# Démarrer tous les services en arrière-plan
docker compose up -d

# Suivre les logs en temps réel
docker compose logs -f web
```

Au **premier démarrage**, le conteneur `web` effectue automatiquement :
1. ⏳ Attente que PostgreSQL soit prêt
2. 📦 Application des migrations (`python manage.py migrate`)
3. 📂 Collecte des fichiers statiques (`collectstatic`)
4. 🌱 Chargement des données de démo (si `LOAD_DEMO_DATA=true`)
5. 🚀 Démarrage de Gunicorn

---

## ✅ Étape 3 — Vérifier le déploiement

```bash
# État des conteneurs (tous doivent être "Up")
docker compose ps

# Tester que l'app répond
curl http://localhost/

# Voir les logs de chaque service
docker compose logs db
docker compose logs web
docker compose logs nginx
```

Ouvrez votre navigateur sur **http://localhost** — vous devriez voir la page d'accueil MediBook.

---

## 👤 Comptes de démo (si LOAD_DEMO_DATA=true)

| Rôle | Identifiant | Mot de passe |
|------|-------------|-------------|
| Administrateur | `admin` | `Admin@2025` |
| Médecin (exemple) | `dr_martin` | `Medecin@2025` |
| Patient | `patient1` | `Patient@2025` |

---

## 🔧 Commandes utiles

```bash
# Arrêter les services
docker compose stop

# Arrêter et supprimer les conteneurs (les volumes sont conservés)
docker compose down

# Supprimer TOUT y compris les données (⚠️ irréversible)
docker compose down -v

# Relancer uniquement le service web (après modification du code)
docker compose up -d --build web

# Exécuter des commandes Django dans le conteneur
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py shell

# Sauvegarde de la base de données
docker compose exec db pg_dump -U medibook_user medibook_db > backup_$(date +%Y%m%d).sql

# Restaurer une sauvegarde
docker compose exec -T db psql -U medibook_user medibook_db < backup_20260524.sql
```

---

## 📸 Photos des médecins

Les photos uploadées sont stockées dans le **volume Docker `media_data`** (persistant entre les redémarrages) :
- Photos professionnelles des médecins → `/app/media/medecins/photos/`
- Photos de profil des utilisateurs → `/app/media/profiles/`

Pour qu'un médecin ajoute sa photo :
1. Se connecter avec son compte médecin
2. Aller sur **Mon Profil** (menu utilisateur)
3. Dans la section *Photo professionnelle*, cliquer sur le champ et choisir une image
4. Cliquer **Sauvegarder**

---

## 🌐 Déploiement sur un VPS (production)

### 1. Préparer le serveur (Ubuntu/Debian)

```bash
# Mettre à jour le système
sudo apt update && sudo apt upgrade -y

# Installer Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker

# Vérifier
docker --version
docker compose version
```

### 2. Cloner le projet

```bash
git clone https://github.com/votre-user/medibook.git
cd medibook
```

### 3. Configurer et démarrer

```bash
cp .env.example .env
nano .env   # remplir les valeurs

docker compose build
docker compose up -d
```

### 4. Configurer HTTPS avec Nginx + Certbot (optionnel mais recommandé)

```bash
# Installer Certbot
sudo apt install certbot python3-certbot-nginx -y

# Obtenir un certificat SSL
sudo certbot --nginx -d votre-domaine.com

# Renouvellement automatique
sudo systemctl enable certbot.timer
```

Mettez à jour `nginx.conf` pour ajouter le bloc HTTPS, ou utilisez un proxy Nginx externe.

---

## 🔄 Mise à jour de l'application

```bash
# Récupérer les dernières modifications
git pull origin main

# Reconstruire et redémarrer le service web
docker compose up -d --build web

# Vérifier que tout fonctionne
docker compose logs -f web
```

---

## 🩺 Dépannage

### La base de données ne démarre pas
```bash
docker compose logs db
# Vérifier l'espace disque disponible
df -h
```

### Erreur "SECRET_KEY non défini"
→ Vérifiez que le fichier `.env` existe et contient `SECRET_KEY=...`

### Les fichiers statiques ne s'affichent pas
```bash
docker compose exec web python manage.py collectstatic --noinput
docker compose restart nginx
```

### Les photos uploadées disparaissent après redémarrage
→ Vérifiez que le volume `media_data` est bien défini dans `docker-compose.yml`
```bash
docker volume ls | grep media
```

### Port 80 déjà utilisé
→ Changez le port dans `docker-compose.yml` :
```yaml
ports:
  - "8080:80"   # utiliser le port 8080 sur l'hôte
```

---

## 📁 Structure des fichiers Docker

```
projetdjango/
├── Dockerfile          # Image Django/Gunicorn
├── entrypoint.sh       # Script de démarrage (attente DB, migrate, etc.)
├── docker-compose.yml  # Orchestration des 3 services
├── nginx.conf          # Configuration Nginx
├── .env                # Variables d'environnement (ne pas committer !)
└── .env.example        # Modèle de configuration
```
