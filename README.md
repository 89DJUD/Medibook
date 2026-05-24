# MediBook

MediBook est une application web Django pour la prise de rendez-vous medicaux. Elle permet aux patients de trouver un medecin, consulter les specialites disponibles, reserver un rendez-vous et recevoir des notifications. Les medecins disposent aussi d'un espace pour gerer leurs disponibilites, leurs rendez-vous et les comptes-rendus de consultation.

## Fonctionnalites

- Inscription et connexion des patients, medecins et administrateurs
- Liste des medecins avec specialite, experience, tarif et profil detaille
- Prise et suivi des rendez-vous
- Gestion des disponibilites et indisponibilites des medecins
- Tableau de bord adapte au role de l'utilisateur
- Orientation IA vers une specialite selon les symptomes saisis
- Systeme d'avis apres consultation
- Notifications internes
- Donnees de demonstration avec comptes preconfigures

## Technologies

- Python
- Django
- PostgreSQL en Docker
- SQLite en developpement local simple
- Gunicorn
- Nginx
- WhiteNoise
- scikit-learn pour l'orientation IA

## Apercu de l'application

### Page d'accueil

![Page d'accueil MediBook](https://github.com/89DJUD/projetdjangomed/raw/main/docs/screenshots/home.png)

### Liste des medecins

![Liste des medecins](https://github.com/89DJUD/projetdjangomed/raw/main/docs/screenshots/doctors.png)

### Orientation IA

![Orientation IA](https://github.com/89DJUD/projetdjangomed/raw/main/docs/screenshots/orientation.png)

## Installation locale

Clonez le projet:

```powershell
git clone https://github.com/89DJUD/projetdjangomed.git
cd projetdjangomed
```

Creez et activez un environnement virtuel:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

Installez les dependances:

```powershell
pip install -r requirements.txt
```

Creez un fichier `.env` a partir de l'exemple:

```powershell
Copy-Item .env.example .env
```

Pour un lancement local avec SQLite, laissez `DB_HOST` vide dans `.env`:

```env
DB_HOST=
```

Appliquez les migrations:

```powershell
python manage.py migrate
```

Chargez les donnees de demonstration:

```powershell
python seed_data.py
```

Lancez le serveur:

```powershell
python manage.py runserver
```

Puis ouvrez:

```text
http://127.0.0.1:8000/
```

## Lancement avec Docker

Copiez le fichier d'environnement:

```powershell
Copy-Item .env.example .env
```

Verifiez les variables importantes dans `.env`, notamment:

```env
SECRET_KEY=...
DEBUG=False
DB_HOST=db
LOAD_DEMO_DATA=true
```

Demarrez les services:

```powershell
docker compose up --build
```

L'application sera disponible sur:

```text
http://localhost:8080/
```

## Comptes de demonstration

Apres execution de `seed_data.py`:

```text
Admin   : admin     / Admin@2025
Patient : patient1  / Patient@2025
Medecin : dr_martin / Medecin@2025
```

## Notes

- Le fichier `.env` ne doit pas etre envoye sur GitHub.
- Les tarifs de demonstration sont exprimes en dirhams marocains `DH`.
- Les photos de medecins sont telechargees automatiquement si internet est disponible. Sinon, des avatars locaux sont generes.
