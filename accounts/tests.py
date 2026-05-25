from django.test import TestCase, Client
from django.urls import reverse
from .models import User


class UserModelTest(TestCase):
    """Tests du modèle User."""

    def setUp(self):
        self.patient = User.objects.create_user(
            username='patient_test', email='patient@test.com',
            password='Test@1234', role=User.ROLE_PATIENT,
            first_name='Ali', last_name='Hassan',
        )
        self.medecin = User.objects.create_user(
            username='medecin_test', email='medecin@test.com',
            password='Test@1234', role=User.ROLE_MEDECIN,
        )
        self.admin = User.objects.create_user(
            username='admin_test', email='admin@test.com',
            password='Test@1234', role=User.ROLE_ADMIN,
        )

    def test_is_patient(self):
        self.assertTrue(self.patient.is_patient())
        self.assertFalse(self.medecin.is_patient())

    def test_is_medecin(self):
        self.assertTrue(self.medecin.is_medecin())
        self.assertFalse(self.patient.is_medecin())

    def test_is_admin(self):
        self.assertTrue(self.admin.is_admin())
        self.assertFalse(self.patient.is_admin())

    def test_str_contient_nom(self):
        self.assertIn('Ali', str(self.patient))

    def test_role_defaut_patient(self):
        user = User.objects.create_user(username='u_defaut', password='pass')
        self.assertEqual(user.role, User.ROLE_PATIENT)


class ConnexionViewTest(TestCase):
    """Tests de la vue connexion."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser', password='Test@1234',
            role=User.ROLE_PATIENT,
        )

    def test_page_connexion_accessible(self):
        response = self.client.get(reverse('accounts:connexion'))
        self.assertEqual(response.status_code, 200)

    def test_connexion_valide_redirige(self):
        response = self.client.post(reverse('accounts:connexion'), {
            'username': 'testuser',
            'password': 'Test@1234',
        })
        self.assertRedirects(response, reverse('dashboard:accueil'), fetch_redirect_response=False)

    def test_connexion_invalide_reste_sur_page(self):
        response = self.client.post(reverse('accounts:connexion'), {
            'username': 'testuser',
            'password': 'mauvais_mdp',
        })
        self.assertEqual(response.status_code, 200)


class InscriptionViewTest(TestCase):
    """Tests de la vue inscription."""

    def setUp(self):
        self.client = Client()

    def test_page_inscription_accessible(self):
        response = self.client.get(reverse('accounts:inscription'))
        self.assertEqual(response.status_code, 200)

    def test_inscription_cree_utilisateur(self):
        self.client.post(reverse('accounts:inscription'), {
            'username': 'nouveau_patient',
            'first_name': 'Fatima',
            'last_name': 'Benali',
            'email': 'fatima@test.com',
            'password1': 'Medibook@2025',
            'password2': 'Medibook@2025',
        })
        self.assertTrue(User.objects.filter(username='nouveau_patient').exists())

    def test_inscription_mdp_non_identiques_echoue(self):
        self.client.post(reverse('accounts:inscription'), {
            'username': 'user_bad',
            'email': 'bad@test.com',
            'password1': 'Medibook@2025',
            'password2': 'AutreMdp@2025',
        })
        self.assertFalse(User.objects.filter(username='user_bad').exists())


class DeconnexionViewTest(TestCase):
    """Tests de la vue déconnexion."""

    def setUp(self):
        self.client = Client()
        User.objects.create_user(username='user_deco', password='Test@1234')

    def test_deconnexion_redirige(self):
        self.client.login(username='user_deco', password='Test@1234')
        response = self.client.get(reverse('accounts:deconnexion'))
        self.assertEqual(response.status_code, 302)


class MotDePasseOublieTest(TestCase):
    """Tests de la réinitialisation du mot de passe."""

    def setUp(self):
        self.client = Client()
        User.objects.create_user(
            username='user_reset', email='reset@test.com',
            password='OldPass@2025',
        )

    def test_page_accessible(self):
        response = self.client.get(reverse('accounts:password_reset'))
        self.assertEqual(response.status_code, 200)

    def test_email_existant_passe_etape2(self):
        response = self.client.post(reverse('accounts:password_reset'), {
            'email': 'reset@test.com',
        })
        self.assertEqual(response.context['etape'], 2)

    def test_email_inexistant_reste_etape1(self):
        response = self.client.post(reverse('accounts:password_reset'), {
            'email': 'inexistant@test.com',
        })
        self.assertEqual(response.status_code, 200)
