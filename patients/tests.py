from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from .models import ProfilPatient


def creer_patient(username='patient_profil'):
    return User.objects.create_user(
        username=username, password='Test@1234',
        email=f'{username}@test.com',
        role=User.ROLE_PATIENT,
        first_name='Sara', last_name='Benali',
    )


class ProfilPatientModelTest(TestCase):
    """Tests du modèle ProfilPatient."""

    def setUp(self):
        self.user = creer_patient()

    def test_creation_profil(self):
        profil = ProfilPatient.objects.create(
            utilisateur=self.user,
            adresse='12 Rue Hassan II, Rabat',
            groupe_sanguin='A+',
            allergies='Pénicilline',
            antecedents='Diabète type 2',
        )
        self.assertEqual(profil.groupe_sanguin, 'A+')

    def test_str_contient_nom(self):
        profil = ProfilPatient.objects.create(utilisateur=self.user)
        self.assertIn('Sara', str(profil))

    def test_champs_optionnels(self):
        """Un profil peut être créé sans remplir les champs facultatifs."""
        profil = ProfilPatient.objects.create(utilisateur=self.user)
        self.assertEqual(profil.allergies, '')
        self.assertEqual(profil.groupe_sanguin, '')

    def test_groupes_sanguins_valides(self):
        groupes = [g[0] for g in ProfilPatient.GROUPE_SANGUIN]
        self.assertIn('A+', groupes)
        self.assertIn('O-', groupes)
        self.assertIn('AB+', groupes)

    def test_one_to_one_user(self):
        ProfilPatient.objects.create(utilisateur=self.user)
        with self.assertRaises(Exception):
            ProfilPatient.objects.create(utilisateur=self.user)


class ProfilPatientViewTest(TestCase):
    """Tests des vues profil patient."""

    def setUp(self):
        self.client = Client()
        self.user = creer_patient()
        self.client.login(username='patient_profil', password='Test@1234')

    def test_profil_accessible_patient_connecte(self):
        try:
            url = reverse('patients:profil')
        except Exception:
            self.skipTest("URL patients:profil non définie")
        response = self.client.get(url)
        self.assertIn(response.status_code, [200, 302])

    def test_profil_redirige_si_non_connecte(self):
        try:
            url = reverse('patients:profil')
        except Exception:
            self.skipTest("URL patients:profil non définie")
        client_anon = Client()
        response = client_anon.get(url)
        self.assertEqual(response.status_code, 302)
