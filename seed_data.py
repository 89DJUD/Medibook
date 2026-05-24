"""
Script pour peupler la base de donnees avec des donnees de demo.
Les photos des medecins sont telechargees depuis randomuser.me (free, no copyright).
Si pas de connexion internet, un avatar SVG (initiales) est genere comme fallback.
"""
import os
import shutil
import urllib.request
import urllib.error
from pathlib import Path

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'medibook.settings')
django.setup()

from django.conf import settings
from accounts.models import User
from doctors.models import Medecin, Specialite
from patients.models import ProfilPatient


# ─────────────────────────────────────────────────────────────────────────────
# Helpers : téléchargement de photo + avatar SVG de secours
# ─────────────────────────────────────────────────────────────────────────────

def download_photo(username, genre, index, subfolder='medecins/photos'):
    """
    Tente de télécharger une photo depuis randomuser.me.
    genre : 'men' ou 'women'
    index : entier 1–99
    Retourne le chemin relatif (depuis MEDIA_ROOT) ou None si échec.
    """
    output_dir = Path(settings.MEDIA_ROOT) / subfolder
    output_dir.mkdir(parents=True, exist_ok=True)

    filename  = f'{username}.jpg'
    filepath  = output_dir / filename
    media_rel = f'{subfolder}/{filename}'

    # Déjà téléchargé → on réutilise
    if filepath.exists() and filepath.stat().st_size > 1000:
        return media_rel

    url = f'https://randomuser.me/api/portraits/{genre}/{index}.jpg'
    try:
        urllib.request.urlretrieve(url, filepath)
        print(f'  OK Photo telechargee : {url}')
        return media_rel
    except (urllib.error.URLError, OSError) as e:
        print(f'  WARNING Impossible de telecharger {url} : {e}')
        # On supprime un fichier incomplet éventuel
        if filepath.exists():
            filepath.unlink()
        return None


def create_avatar(username, first_name, last_name, color, subfolder='profiles'):
    """Crée un avatar SVG local (initiales sur fond coloré) — utilisé en fallback."""
    output_dir = Path(settings.MEDIA_ROOT) / subfolder
    output_dir.mkdir(parents=True, exist_ok=True)

    filename  = f'{username}_avatar.svg'
    filepath  = output_dir / filename
    media_rel = f'{subfolder}/{filename}'

    if not filepath.exists():
        initials = f'{first_name[:1]}{last_name[:1]}'.upper()
        fill = f'rgb({color[0]}, {color[1]}, {color[2]})'
        filepath.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="320" viewBox="0 0 320 320">'
            f'<rect width="320" height="320" rx="160" fill="{fill}"/>'
            f'<circle cx="160" cy="160" r="142" fill="none" stroke="white" stroke-width="10"/>'
            f'<text x="50%" y="54%" text-anchor="middle" dominant-baseline="middle" '
            f'font-family="Arial, sans-serif" font-size="104" font-weight="700" fill="white">{initials}</text>'
            f'</svg>',
            encoding='utf-8',
        )

    return media_rel


def copy_local_photo(username, source_filename, subfolder='medecins/photos'):
    output_dir = Path(settings.MEDIA_ROOT) / subfolder
    output_dir.mkdir(parents=True, exist_ok=True)

    source = Path.home() / 'Downloads' / source_filename
    if not source.exists():
        return None

    filename = f'{username}{source.suffix.lower()}'
    filepath = output_dir / filename
    if not filepath.exists() or filepath.stat().st_size != source.stat().st_size:
        shutil.copy2(source, filepath)
    return f'{subfolder}/{filename}'


def get_doctor_photo(username, first_name, last_name, color, genre, photo_index, local_photo=None):
    """
    Retourne la meilleure photo disponible :
      1. Photo JPG téléchargée depuis randomuser.me
      2. Avatar SVG généré localement (fallback)
    """
    if local_photo:
        photo = copy_local_photo(username, local_photo)
        if photo:
            return photo

    photo = download_photo(username, genre, photo_index)
    if photo:
        return photo
    # Fallback : avatar SVG dans medecins/photos/
    return create_avatar(username, first_name, last_name, color, subfolder='medecins/photos')


# ─────────────────────────────────────────────────────────────────────────────
# Spécialités
# ─────────────────────────────────────────────────────────────────────────────

specialites_data = [
    ('Medecine generale', 'Prise en charge globale des patients'),
    ('Cardiologie', 'Maladies du coeur et du systeme cardiovasculaire'),
    ('Dermatologie', 'Maladies de la peau, des cheveux et des ongles'),
    ('Pediatrie', "Medecine de l'enfant et de l'adolescent"),
    ('Gynecologie', 'Sante de la femme'),
    ('Ophtalmologie', 'Maladies des yeux et de la vision'),
    ('Dentisterie', 'Soins dentaires et bucco-dentaires'),
    ('ORL', 'Oreille, nez, gorge'),
    ('Neurologie', 'Maladies du systeme nerveux'),
    ('Radiologie', 'Imagerie medicale'),
    ('Psychiatrie', 'Sante mentale et accompagnement psychologique'),
    ('Orthopedie', 'Os, articulations, muscles et traumatologie'),
    ('Endocrinologie', 'Diabete, hormones et troubles metaboliques'),
    ('Gastro-enterologie', 'Maladies digestives et hepatiques'),
    ('Pneumologie', 'Maladies respiratoires et suivi pulmonaire'),
]

for nom, desc in specialites_data:
    Specialite.objects.update_or_create(nom=nom, defaults={'description': desc})
print(f'OK {len(specialites_data)} spécialités disponibles')


# ─────────────────────────────────────────────────────────────────────────────
# Administrateur
# ─────────────────────────────────────────────────────────────────────────────

if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser(
        username='admin',
        email='admin@medibook.dz',
        password='Admin@2025',
        first_name='Admin',
        last_name='MediBook',
        role='admin',
    )
    print('OK Superuser admin créé (admin / Admin@2025)')


# ─────────────────────────────────────────────────────────────────────────────
# Patients
# ─────────────────────────────────────────────────────────────────────────────

patients_data = [
    ('patient1', 'Marie',  'Dupont', 'patient1@medibook.dz', '+213 555 10 10 10'),
    ('patient2', 'Ahmed',  'Benali', 'patient2@medibook.dz', '+213 555 20 20 20'),
]

for username, first, last, email, phone in patients_data:
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'first_name': first, 'last_name': last,
            'email': email, 'role': User.ROLE_PATIENT, 'telephone': phone,
        },
    )
    if created:
        user.set_password('Patient@2025')
    user.first_name = first
    user.last_name  = last
    user.email      = email
    user.role       = User.ROLE_PATIENT
    user.telephone  = phone
    user.save()
    ProfilPatient.objects.get_or_create(utilisateur=user)

print('OK Patients de démo disponibles (password: Patient@2025)')


# ─────────────────────────────────────────────────────────────────────────────
# Médecins  — genre + photo_index permettent de récupérer la photo sur randomuser.me
#  URL pattern : https://randomuser.me/api/portraits/{men|women}/{1-99}.jpg
# ─────────────────────────────────────────────────────────────────────────────

medecins_data = [
    {
        'username': 'dr_martin',
        'first': 'Jean', 'last': 'Martin',
        'email': 'dr.martin@medibook.dz',
        'specialites': ['Cardiologie'],
        'exp': 15, 'phone': '+213 555 00 10 01',
        'address': 'Centre Medical El Biar, Alger',
        'tarif': 350, 'ordre': 'ORD-CASA-1001',
        'color': (14, 165, 233),
        'genre': 'men',   'photo_index': 11,
        'local_photo': '1620224251-medecin-generaliste.avif',
    },
    {
        'username': 'dr_amrani',
        'first': 'Fatima', 'last': 'Amrani',
        'email': 'dr.amrani@medibook.dz',
        'specialites': ['Dermatologie'],
        'exp': 8, 'phone': '+213 555 00 10 02',
        'address': 'Clinique Hydra Sante, Alger',
        'tarif': 300, 'ordre': 'ORD-CASA-1002',
        'color': (244, 114, 182),
        'genre': 'women', 'photo_index': 22,
        'local_photo': 'retraite_medecins.jpg',
    },
    {
        'username': 'dr_boudiaf',
        'first': 'Karim', 'last': 'Boudiaf',
        'email': 'dr.boudiaf@medibook.dz',
        'specialites': ['Pediatrie'],
        'exp': 12, 'phone': '+213 555 00 10 03',
        'address': 'Cabinet Enfants Bellevue, Oran',
        'tarif': 250, 'ordre': 'ORD-RABAT-1003',
        'color': (34, 197, 94),
        'genre': 'men',   'photo_index': 33,
    },
    {
        'username': 'dr_zeroual',
        'first': 'Samira', 'last': 'Zeroual',
        'email': 'dr.zeroual@medibook.dz',
        'specialites': ['Gynecologie'],
        'exp': 10, 'phone': '+213 555 00 10 04',
        'address': 'Maison Medicale Sidi Yahia, Alger',
        'tarif': 400, 'ordre': 'ORD-CASA-1004',
        'color': (168, 85, 247),
        'genre': 'women', 'photo_index': 44,
        'local_photo': 'Médecin-avec-masque.jpg',
    },
    {
        'username': 'dr_haddad',
        'first': 'Nadia', 'last': 'Haddad',
        'email': 'dr.haddad@medibook.dz',
        'specialites': ['Ophtalmologie'],
        'exp': 18, 'phone': '+213 555 00 10 05',
        'address': 'Centre Vision Didouche, Alger',
        'tarif': 450, 'ordre': 'ORD-CASA-1005',
        'color': (20, 184, 166),
        'genre': 'women', 'photo_index': 55,
    },
    {
        'username': 'dr_benali',
        'first': 'Mourad', 'last': 'Benali',
        'email': 'dr.benali@medibook.dz',
        'specialites': ['Dentisterie'],
        'exp': 9, 'phone': '+213 555 00 10 06',
        'address': 'Cabinet Dentaire Akid Lotfi, Oran',
        'tarif': 250, 'ordre': 'ORD-RABAT-1006',
        'color': (59, 130, 246),
        'genre': 'men',   'photo_index': 46,
        'local_photo': 'Profession_Dentiste_Clinique_dentaire_RDP.jpg',
    },
    {
        'username': 'dr_aitsaid',
        'first': 'Lina', 'last': 'Ait Said',
        'email': 'dr.aitsaid@medibook.dz',
        'specialites': ['ORL'],
        'exp': 7, 'phone': '+213 555 00 10 07',
        'address': 'Clinique Les Oliviers, Tizi Ouzou',
        'tarif': 300, 'ordre': 'ORD-TANGER-1007',
        'color': (245, 158, 11),
        'genre': 'women', 'photo_index': 17,
    },
    {
        'username': 'dr_rahmani',
        'first': 'Omar', 'last': 'Rahmani',
        'email': 'dr.rahmani@medibook.dz',
        'specialites': ['Neurologie'],
        'exp': 16, 'phone': '+213 555 00 10 08',
        'address': 'Centre Neuro Constantine',
        'tarif': 500, 'ordre': 'ORD-FES-1008',
        'color': (99, 102, 241),
        'genre': 'men',   'photo_index': 68,
    },
    {
        'username': 'dr_mansouri',
        'first': 'Sofiane', 'last': 'Mansouri',
        'email': 'dr.mansouri@medibook.dz',
        'specialites': ['Radiologie'],
        'exp': 11, 'phone': '+213 555 00 10 09',
        'address': 'Centre Imagerie El Mouradia, Alger',
        'tarif': 400, 'ordre': 'ORD-CASA-1009',
        'color': (100, 116, 139),
        'genre': 'men',   'photo_index': 79,
    },
    {
        'username': 'dr_kaci',
        'first': 'Yasmine', 'last': 'Kaci',
        'email': 'dr.kaci@medibook.dz',
        'specialites': ['Psychiatrie'],
        'exp': 13, 'phone': '+213 555 00 10 10',
        'address': 'Cabinet Equilibre, Alger',
        'tarif': 450, 'ordre': 'ORD-CASA-1010',
        'color': (236, 72, 153),
        'genre': 'women', 'photo_index': 30,
    },
    {
        'username': 'dr_saadi',
        'first': 'Rachid', 'last': 'Saadi',
        'email': 'dr.saadi@medibook.dz',
        'specialites': ['Orthopedie'],
        'exp': 20, 'phone': '+213 555 00 10 11',
        'address': 'Clinique Orthopedique Annaba',
        'tarif': 450, 'ordre': 'ORD-MARRAKECH-1011',
        'color': (239, 68, 68),
        'genre': 'men',   'photo_index': 51,
    },
    {
        'username': 'dr_belkhir',
        'first': 'Amina', 'last': 'Belkhir',
        'email': 'dr.belkhir@medibook.dz',
        'specialites': ['Endocrinologie', 'Medecine generale'],
        'exp': 14, 'phone': '+213 555 00 10 12',
        'address': 'Centre Diabete et Nutrition, Alger',
        'tarif': 350, 'ordre': 'ORD-CASA-1012',
        'color': (16, 185, 129),
        'genre': 'women', 'photo_index': 62,
    },
]

print('\nTéléchargement des photos des médecins...')
for item in medecins_data:
    print(f"  - Dr. {item['first']} {item['last']}")

    # ── Utilisateur ───────────────────────────────────────────────────────────
    user, created = User.objects.get_or_create(
        username=item['username'],
        defaults={
            'first_name': item['first'], 'last_name': item['last'],
            'email': item['email'], 'role': User.ROLE_MEDECIN,
        },
    )
    if created:
        user.set_password('Medecin@2025')

    user.first_name = item['first']
    user.last_name  = item['last']
    user.email      = item['email']
    user.role       = User.ROLE_MEDECIN
    user.telephone  = item['phone']
    # Photo de profil utilisateur = même photo que le médecin (fallback avatar SVG si pas d'internet)
    doctor_photo = get_doctor_photo(
        item['username'], item['first'], item['last'],
        item['color'], item['genre'], item['photo_index'], item.get('local_photo'),
    )
    user.photo = doctor_photo
    user.save()

    # ── Profil médecin ────────────────────────────────────────────────────────
    primary_specialite = item['specialites'][0]
    medecin, _ = Medecin.objects.update_or_create(
        utilisateur=user,
        defaults={
            'photo_profil':      doctor_photo,
            'telephone_pro':     item['phone'],
            'adresse_cabinet':   item['address'],
            'description': (
                f"Dr. {item['first']} {item['last']} accompagne ses patients en "
                f"{primary_specialite.lower()} avec {item['exp']} ans d'expérience."
            ),
            'annees_experience': item['exp'],
            'numero_ordre':      item['ordre'],
            'tarif_consultation': item['tarif'],
            'est_actif': True,
        },
    )
    medecin.specialites.set(Specialite.objects.filter(nom__in=item['specialites']))

print(f'\nOK {len(medecins_data)} médecins de démo disponibles (password: Medecin@2025)')

print('\n=== Données de démo créées avec succès ! ===')
print('Admin   : admin    / Admin@2025')
print('Patient : patient1 / Patient@2025')
print('Médecin : dr_martin / Medecin@2025')
