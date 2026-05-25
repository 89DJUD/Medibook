from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from .models import Medecin, Specialite


def creer_medecin(username='dr_test', last_name='Test'):
    """Helper : crée un utilisateur médecin + profil Medecin."""
    specialite, _ = Specialite.objects.get_or_create(nom='Cardiologie')
    user = User.objects.create_user(
        username=username, password='Test@1234',
        role=User.ROLE_MEDECIN,
        first_name='Karim', last_name=last_name,
        email=f'{username}@test.com',
    )
    medecin = Medecin.objects.create(
        utilisateur=user,
        telephone_pro='+212 600 000 000',
        adresse_cabinet='Clinique Test, Casablanca',
        annees_experience=5,
        tarif_consultation=300,
        est_actif=True,
    )
    medecin.specialites.add(specialite)
    return medecin


class SpecialiteModelTest(TestCase):
    """Tests du modèle Spécialité."""

    def test_creation_specialite(self):
        s = Specialite.objects.create(nom='Neurologie')
        self.assertEqual(str(s), 'Neurologie')

    def test_specialite_unique(self):
        Specialite.objects.create(nom='Ophtalmologie')
        with self.assertRaises(Exception):
            Specialite.objects.create(nom='Ophtalmologie')


class MedecinModelTest(TestCase):
    """Tests du modèle Medecin."""

    def setUp(self):
        self.medecin = creer_medecin()

    def test_str_contient_dr(self):
        self.assertIn('Dr.', str(self.medecin))

    def test_specialites_liste(self):
        self.assertIn('Cardiologie', self.medecin.specialites_liste())

    def test_get_photo_url_sans_photo(self):
        self.assertIsNone(self.medecin.get_photo_url())

    def test_medecin_actif_par_defaut(self):
        self.assertTrue(self.medecin.est_actif)


class ListeMedecinsViewTest(TestCase):
    """Tests de la liste des médecins."""

    def setUp(self):
        self.client = Client()
        creer_medecin()

    def test_liste_accessible_sans_connexion(self):
        response = self.client.get(reverse('doctors:liste'))
        self.assertEqual(response.status_code, 200)

    def test_liste_contient_medecins(self):
        response = self.client.get(reverse('doctors:liste'))
        self.assertContains(response, 'Karim')

    def test_recherche_par_nom(self):
        response = self.client.get(reverse('doctors:liste'), {'q': 'Karim'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim')

    def test_recherche_inexistant(self):
        response = self.client.get(reverse('doctors:liste'), {'q': 'XYZ_Inconnu'})
        self.assertNotContains(response, 'Karim')


class DetailMedecinViewTest(TestCase):
    """Tests de la page détail d'un médecin."""

    def setUp(self):
        self.client = Client()
        self.medecin = creer_medecin()

    def test_detail_accessible(self):
        response = self.client.get(reverse('doctors:detail', args=[self.medecin.pk]))
        self.assertEqual(response.status_code, 200)

    def test_detail_contient_nom(self):
        response = self.client.get(reverse('doctors:detail', args=[self.medecin.pk]))
        self.assertContains(response, 'Karim')

    def test_detail_medecin_inactif_404(self):
        self.medecin.est_actif = False
        self.medecin.save()
        response = self.client.get(reverse('doctors:detail', args=[self.medecin.pk]))
        self.assertEqual(response.status_code, 404)


class SpecialitesViewTest(TestCase):
    """Tests de la page des spécialités."""

    def test_specialites_accessibles(self):
        response = self.client.get(reverse('doctors:specialites'))
        self.assertEqual(response.status_code, 200)
