from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from .models import Notification
from .utils import creer_notification


def creer_user(username='notif_user', role=None):
    if role is None:
        role = User.ROLE_PATIENT
    return User.objects.create_user(
        username=username, password='Test@1234',
        email=f'{username}@test.com', role=role,
    )


class NotificationModelTest(TestCase):
    """Tests du modèle Notification."""

    def setUp(self):
        self.user = creer_user()

    def test_creation_notification(self):
        notif = Notification.objects.create(
            utilisateur=self.user,
            titre='Test titre',
            message='Message de test',
            type_notif=Notification.TYPE_INFO,
        )
        self.assertEqual(notif.titre, 'Test titre')
        self.assertFalse(notif.est_lue)

    def test_str_contient_titre(self):
        notif = Notification.objects.create(
            utilisateur=self.user,
            titre='Alerte test',
            message='Contenu',
            type_notif=Notification.TYPE_ALERTE,
        )
        self.assertIn('Alerte test', str(notif))

    def test_non_lue_par_defaut(self):
        notif = Notification.objects.create(
            utilisateur=self.user,
            titre='Info',
            message='Bonjour',
        )
        self.assertFalse(notif.est_lue)

    def test_types_disponibles(self):
        types = [t[0] for t in Notification.TYPES]
        self.assertIn('info', types)
        self.assertIn('succes', types)
        self.assertIn('alerte', types)
        self.assertIn('erreur', types)

    def test_marquer_comme_lue(self):
        notif = Notification.objects.create(
            utilisateur=self.user,
            titre='Lu',
            message='Contenu lu',
        )
        notif.est_lue = True
        notif.save()
        notif.refresh_from_db()
        self.assertTrue(notif.est_lue)


class CreerNotificationUtilTest(TestCase):
    """Tests de la fonction utilitaire creer_notification."""

    def setUp(self):
        self.user = creer_user('util_user')

    def test_cree_notification_en_bd(self):
        creer_notification(self.user, 'Titre util', 'Message util', 'info')
        self.assertTrue(
            Notification.objects.filter(utilisateur=self.user, titre='Titre util').exists()
        )

    def test_type_par_defaut_info(self):
        creer_notification(self.user, 'Sans type', 'Message')
        notif = Notification.objects.get(utilisateur=self.user, titre='Sans type')
        self.assertEqual(notif.type_notif, 'info')

    def test_type_succes(self):
        creer_notification(self.user, 'RDV confirmé', 'Votre RDV est confirmé', 'succes')
        notif = Notification.objects.get(utilisateur=self.user, titre='RDV confirmé')
        self.assertEqual(notif.type_notif, 'succes')

    def test_plusieurs_notifications_meme_user(self):
        creer_notification(self.user, 'Notif 1', 'Msg 1')
        creer_notification(self.user, 'Notif 2', 'Msg 2')
        nb = Notification.objects.filter(utilisateur=self.user).count()
        self.assertEqual(nb, 2)
