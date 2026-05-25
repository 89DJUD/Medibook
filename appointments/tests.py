from django.test import TestCase, Client
from django.urls import reverse
from datetime import date, time, timedelta
from accounts.models import User
from doctors.models import Medecin, Specialite
from schedules.models import Disponibilite
from .models import RendezVous, Avis


def creer_utilisateurs():
    """Helper : crée patient + médecin."""
    specialite, _ = Specialite.objects.get_or_create(nom='Cardiologie')

    patient = User.objects.create_user(
        username='patient_rdv', password='Test@1234',
        role=User.ROLE_PATIENT, email='patient@rdv.com',
    )
    medecin_user = User.objects.create_user(
        username='dr_rdv', password='Test@1234',
        role=User.ROLE_MEDECIN, email='dr@rdv.com',
    )
    medecin = Medecin.objects.create(
        utilisateur=medecin_user,
        telephone_pro='+212 600 000 001',
        adresse_cabinet='Cabinet Test, Rabat',
        tarif_consultation=250,
        est_actif=True,
    )
    medecin.specialites.add(specialite)

    # Disponibilité tous les jours
    for jour in range(7):
        Disponibilite.objects.create(
            medecin=medecin, jour=jour,
            heure_debut=time(8, 0), heure_fin=time(17, 0),
            duree_rdv=30, est_active=True,
        )
    return patient, medecin, specialite


class RendezVousModelTest(TestCase):
    """Tests du modèle RendezVous."""

    def setUp(self):
        self.patient, self.medecin, self.specialite = creer_utilisateurs()
        self.rdv = RendezVous.objects.create(
            patient=self.patient,
            medecin=self.medecin,
            specialite=self.specialite,
            date=date.today() + timedelta(days=3),
            heure=time(9, 0),
            motif='Consultation cardiologie',
        )

    def test_statut_defaut_attente(self):
        self.assertEqual(self.rdv.statut, RendezVous.STATUT_ATTENTE)

    def test_str_rdv(self):
        self.assertIn('RDV', str(self.rdv))

    def test_est_futur(self):
        self.assertTrue(self.rdv.est_futur())

    def test_peut_annuler_attente(self):
        self.assertTrue(self.rdv.peut_annuler())

    def test_ne_peut_annuler_si_termine(self):
        self.rdv.statut = RendezVous.STATUT_TERMINE
        self.rdv.save()
        self.assertFalse(self.rdv.peut_annuler())

    def test_tous_statuts_presents(self):
        statuts = [s[0] for s in RendezVous.STATUTS]
        self.assertIn('attente', statuts)
        self.assertIn('confirme', statuts)
        self.assertIn('annule', statuts)
        self.assertIn('termine', statuts)
        self.assertIn('absent', statuts)


class PrendreRdvViewTest(TestCase):
    """Tests de la vue prise de rendez-vous."""

    def setUp(self):
        self.client = Client()
        self.patient, self.medecin, self.specialite = creer_utilisateurs()
        self.client.login(username='patient_rdv', password='Test@1234')
        self.url = reverse('appointments:prendre_rdv', args=[self.medecin.pk])
        self.date_future = date.today() + timedelta(days=2)

    def test_page_accessible_patient_connecte(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_page_redirige_si_non_connecte(self):
        client_anon = Client()
        response = client_anon.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_voir_creneaux_date_valide(self):
        response = self.client.get(self.url, {'date': str(self.date_future)})
        self.assertEqual(response.status_code, 200)
        self.assertIn('creneaux', response.context)

    def test_reservation_valide(self):
        response = self.client.post(self.url, {
            'date': str(self.date_future),
            'heure': '09:00',
            'motif': 'Test consultation',
        })
        self.assertTrue(RendezVous.objects.filter(
            patient=self.patient,
            medecin=self.medecin,
            date=self.date_future,
        ).exists())

    def test_pas_double_reservation(self):
        """Deux RDV au même créneau sont bloqués."""
        RendezVous.objects.create(
            patient=self.patient, medecin=self.medecin,
            specialite=self.specialite,
            date=self.date_future, heure=time(10, 0),
            motif='Premier RDV',
        )
        response = self.client.post(self.url, {
            'date': str(self.date_future),
            'heure': '10:00',
            'motif': 'Deuxième tentative',
        })
        nb_rdv = RendezVous.objects.filter(
            medecin=self.medecin,
            date=self.date_future,
            heure=time(10, 0),
        ).count()
        self.assertEqual(nb_rdv, 1)


class AnnulationRdvTest(TestCase):
    """Tests d'annulation d'un rendez-vous."""

    def setUp(self):
        self.client = Client()
        self.patient, self.medecin, self.specialite = creer_utilisateurs()
        self.client.login(username='patient_rdv', password='Test@1234')
        self.rdv = RendezVous.objects.create(
            patient=self.patient, medecin=self.medecin,
            specialite=self.specialite,
            date=date.today() + timedelta(days=5),
            heure=time(14, 0), motif='Test',
        )

    def test_annulation_change_statut(self):
        self.client.post(reverse('appointments:annuler_rdv', args=[self.rdv.pk]))
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.statut, RendezVous.STATUT_ANNULE)


class AvisModelTest(TestCase):
    """Tests du modèle Avis."""

    def setUp(self):
        self.patient, self.medecin, self.specialite = creer_utilisateurs()
        self.rdv = RendezVous.objects.create(
            patient=self.patient, medecin=self.medecin,
            specialite=self.specialite,
            date=date.today() - timedelta(days=1),
            heure=time(10, 0), motif='Consultation',
            statut=RendezVous.STATUT_TERMINE,
        )

    def test_creation_avis(self):
        avis = Avis.objects.create(
            rendez_vous=self.rdv, note=5,
            commentaire='Excellent médecin',
        )
        self.assertEqual(avis.note, 5)
        self.assertIn('5', str(avis))
