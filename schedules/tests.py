from django.test import TestCase, Client
from django.urls import reverse
from datetime import time, date, timedelta
from accounts.models import User
from doctors.models import Medecin, Specialite
from .models import Disponibilite, Indisponibilite


def creer_medecin_avec_dispo():
    """Helper : crée un médecin avec une disponibilité."""
    specialite, _ = Specialite.objects.get_or_create(nom='Cardiologie')
    user = User.objects.create_user(
        username='dr_dispo', password='Test@1234',
        role=User.ROLE_MEDECIN, email='dr_dispo@test.com',
        first_name='Marc', last_name='Dupont',
    )
    medecin = Medecin.objects.create(
        utilisateur=user,
        telephone_pro='+212 600 000 010',
        adresse_cabinet='Cabinet Dispo, Casablanca',
        tarif_consultation=300,
        est_actif=True,
    )
    medecin.specialites.add(specialite)
    dispo = Disponibilite.objects.create(
        medecin=medecin, jour=0,
        heure_debut=time(8, 0), heure_fin=time(12, 0),
        duree_rdv=30, est_active=True,
    )
    return medecin, dispo


class DisponibiliteModelTest(TestCase):
    """Tests du modèle Disponibilite."""

    def setUp(self):
        self.medecin, self.dispo = creer_medecin_avec_dispo()

    def test_str_contient_jour(self):
        self.assertIn('Lundi', str(self.dispo))

    def test_disponibilite_active_par_defaut(self):
        self.assertTrue(self.dispo.est_active)

    def test_duree_rdv_defaut(self):
        self.assertEqual(self.dispo.duree_rdv, 30)

    def test_unique_together_medecin_jour_heure(self):
        with self.assertRaises(Exception):
            Disponibilite.objects.create(
                medecin=self.medecin, jour=0,
                heure_debut=time(8, 0), heure_fin=time(13, 0),
                duree_rdv=30, est_active=True,
            )

    def test_plusieurs_jours_possibles(self):
        Disponibilite.objects.create(
            medecin=self.medecin, jour=1,
            heure_debut=time(14, 0), heure_fin=time(18, 0),
            duree_rdv=30, est_active=True,
        )
        nb = Disponibilite.objects.filter(medecin=self.medecin).count()
        self.assertEqual(nb, 2)


class IndisponibiliteModelTest(TestCase):
    """Tests du modèle Indisponibilite."""

    def setUp(self):
        self.medecin, _ = creer_medecin_avec_dispo()

    def test_creation_indisponibilite(self):
        indispo = Indisponibilite.objects.create(
            medecin=self.medecin,
            date_debut=date.today() + timedelta(days=5),
            date_fin=date.today() + timedelta(days=10),
            motif='Congrès médical',
        )
        self.assertIn('indisponible', str(indispo))

    def test_str_contient_dates(self):
        debut = date.today() + timedelta(days=3)
        fin = date.today() + timedelta(days=7)
        indispo = Indisponibilite.objects.create(
            medecin=self.medecin,
            date_debut=debut, date_fin=fin,
        )
        self.assertIn(str(debut), str(indispo))


class MesDisponibilitesViewTest(TestCase):
    """Tests de la vue mes_disponibilites."""

    def setUp(self):
        self.client = Client()
        self.medecin, self.dispo = creer_medecin_avec_dispo()
        self.client.login(username='dr_dispo', password='Test@1234')
        self.url = reverse('schedules:mes_disponibilites')

    def test_vue_accessible_medecin(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_redirige_si_non_connecte(self):
        client_anon = Client()
        response = client_anon.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_redirige_si_patient(self):
        patient = User.objects.create_user(
            username='patient_dispo', password='Test@1234',
            role=User.ROLE_PATIENT,
        )
        c = Client()
        c.login(username='patient_dispo', password='Test@1234')
        response = c.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_context_contient_disponibilites(self):
        response = self.client.get(self.url)
        self.assertIn('disponibilites', response.context)

    def test_disponibilites_listees(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.context['disponibilites']), 1)


class AjouterDisponibiliteViewTest(TestCase):
    """Tests de l'ajout de disponibilités."""

    def setUp(self):
        self.client = Client()
        self.medecin, _ = creer_medecin_avec_dispo()
        self.client.login(username='dr_dispo', password='Test@1234')
        self.url = reverse('schedules:ajouter_disponibilite')

    def test_page_accessible_medecin(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_ajout_disponibilite_valide(self):
        response = self.client.post(self.url, {
            'jour': 2,
            'heure_debut': '09:00',
            'heure_fin': '17:00',
            'duree_rdv': 30,
            'est_active': True,
        })
        self.assertTrue(
            Disponibilite.objects.filter(medecin=self.medecin, jour=2).exists()
        )

    def test_ajout_redirige_apres_succes(self):
        response = self.client.post(self.url, {
            'jour': 3,
            'heure_debut': '10:00',
            'heure_fin': '16:00',
            'duree_rdv': 30,
            'est_active': True,
        })
        self.assertRedirects(response, reverse('schedules:mes_disponibilites'))
