from django.test import TestCase, Client
from django.urls import reverse

from .engine import recommander_specialite


class RecommandationEngineTest(TestCase):
    """Tests du moteur d'orientation medicale."""

    def test_retourne_liste(self):
        resultats = recommander_specialite("douleur thoracique palpitations")
        self.assertIsInstance(resultats, list)
        self.assertGreater(len(resultats), 0)

    def test_structure_resultat(self):
        resultats = recommander_specialite("maux de tete migraine")
        self.assertIn('specialite', resultats[0])
        self.assertIn('score', resultats[0])

    def test_cardio_pour_palpitations(self):
        resultats = recommander_specialite("palpitations douleur thoracique essoufflement")
        self.assertEqual(resultats[0]['specialite'], 'Cardiologie')

    def test_psychiatrie_pour_suicide(self):
        resultats = recommander_specialite("je veux me suicider")
        self.assertEqual(resultats[0]['specialite'], 'Psychiatrie')
        self.assertGreater(resultats[0]['score'], 0.8)

    def test_dermato_pour_peau(self):
        resultats = recommander_specialite("boutons acne peau demangeaisons")
        noms = [r['specialite'] for r in resultats]
        self.assertIn('Dermatologie', noms)

    def test_neurologie_pour_migraine(self):
        resultats = recommander_specialite("migraine cephalee maux de tete")
        noms = [r['specialite'] for r in resultats]
        self.assertIn('Neurologie', noms)

    def test_orl_pour_oreille(self):
        resultats = recommander_specialite("otite oreille douleur gorge")
        noms = [r['specialite'] for r in resultats]
        self.assertIn('ORL', noms)

    def test_score_entre_0_et_1(self):
        resultats = recommander_specialite("toux fievre fatigue")
        for r in resultats:
            self.assertGreaterEqual(r['score'], 0)
            self.assertLessEqual(r['score'], 1)

    def test_motif_vide_retourne_medecine_generale(self):
        resultats = recommander_specialite("")
        self.assertEqual(resultats, [{'specialite': 'Medecine generale', 'score': 0}])

    def test_n_resultats_max_3(self):
        resultats = recommander_specialite("douleur fievre toux peau yeux")
        self.assertLessEqual(len(resultats), 3)

    def test_ophtalmologie_pour_yeux(self):
        resultats = recommander_specialite("yeux vision lunettes myopie")
        noms = [r['specialite'] for r in resultats]
        self.assertIn('Ophtalmologie', noms)

    def test_gyneco_pour_grossesse(self):
        resultats = recommander_specialite("grossesse regles cycle menstruel")
        noms = [r['specialite'] for r in resultats]
        self.assertIn('Gynecologie', noms)

    def test_dentisterie_pour_dent(self):
        resultats = recommander_specialite("dent carie douleur dentaire")
        noms = [r['specialite'] for r in resultats]
        self.assertIn('Dentisterie', noms)

    def test_gastro_pour_douleur_ventre(self):
        resultats = recommander_specialite("douleur au ventre et nausee")
        self.assertEqual(resultats[0]['specialite'], 'Gastro-enterologie')


class OrientationViewTest(TestCase):
    """Tests de la vue d'orientation IA."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('ai_orientation:orientation')

    def test_page_accessible_sans_connexion(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_post_avec_motif_retourne_resultats(self):
        response = self.client.post(self.url, {'motif': 'palpitations douleur coeur'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('resultats', response.context)
        self.assertGreater(len(response.context['resultats']), 0)

    def test_post_motif_vide_ne_plante_pas(self):
        response = self.client.post(self.url, {'motif': ''})
        self.assertEqual(response.status_code, 200)

    def test_context_contient_motif(self):
        motif = 'douleur thoracique'
        response = self.client.post(self.url, {'motif': motif})
        self.assertEqual(response.context['motif'], motif)

    def test_get_sans_motif_retourne_page_vide(self):
        response = self.client.get(self.url)
        self.assertEqual(response.context['resultats'], [])
