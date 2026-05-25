"""
Classification automatique des rendez-vous selon l'urgence administrative.
Analyse le motif du patient par correspondance lexicale pondérée.
"""
import unicodedata


def _normaliser(texte):
    nfd = unicodedata.normalize('NFD', texte.lower())
    return ''.join(c for c in nfd if unicodedata.category(c) != 'Mn')


# Mots-clés par niveau d'urgence
MOTS_URGENTS = [
    'urgence', 'urgent', 'saignement', 'hemorragie', 'perte de connaissance',
    'convulsion', 'paralysie', 'difficile respirer', 'souffle coupe',
    'douleur intense', 'douleur insupportable', 'douleur aigue',
    'infarctus', 'crise cardiaque', 'accident vasculaire', 'avc',
    'fracture ouverte', 'brulure grave', 'intoxication', 'overdose',
    'suicide', 'suicider', 'me tuer', 'me faire du mal', 'idees noires',
    'tentative suicide', 'traumatisme grave', 'chute violente',
    'palpitation forte', 'malaise grave', 'evanouissement',
]

MOTS_MODERES = [
    'fievre', 'temperature', 'infection', 'douleur', 'gonflement',
    'inflammation', 'vomissement', 'diarrhee', 'allergie', 'eruption',
    'blessure', 'coupure', 'entorse', 'vertige', 'nausee', 'migraine',
    'insomnie', 'fatigue intense', 'toux persistante', 'difficulte avaler',
    'essoufflement', 'pression thoracique', 'enflure', 'abces', 'kyste',
    'saignement leger', 'brulure', 'plaie', 'contusion',
]


def classifier_urgence(motif):
    """
    Analyse le motif d'un rendez-vous et retourne son niveau d'urgence.

    Returns:
        dict: {
            'niveau': 'urgent' | 'modere' | 'routine',
            'label': str,
            'couleur': str  (classe CSS Tailwind de couleur)
            'icone': str  (classe Font Awesome)
        }
    """
    if not motif or not motif.strip():
        return {
            'niveau': 'routine',
            'label': 'Routine',
            'couleur': 'gray',
            'icone': 'fa-circle-check',
        }

    motif_norm = _normaliser(motif)

    for mot in MOTS_URGENTS:
        if _normaliser(mot) in motif_norm:
            return {
                'niveau': 'urgent',
                'label': 'Urgent',
                'couleur': 'red',
                'icone': 'fa-triangle-exclamation',
            }

    for mot in MOTS_MODERES:
        if _normaliser(mot) in motif_norm:
            return {
                'niveau': 'modere',
                'label': 'Modéré',
                'couleur': 'orange',
                'icone': 'fa-circle-exclamation',
            }

    return {
        'niveau': 'routine',
        'label': 'Routine',
        'couleur': 'green',
        'icone': 'fa-circle-check',
    }


def analyser_urgences_liste(rdv_list):
    """
    Annote une liste de rendez-vous avec leur niveau d'urgence.
    Retourne la liste triée : urgents en premier, puis modérés, puis routine.
    """
    ORDRE = {'urgent': 0, 'modere': 1, 'routine': 2}
    annotated = []
    for rdv in rdv_list:
        rdv.urgence = classifier_urgence(rdv.motif)
        annotated.append(rdv)
    return sorted(annotated, key=lambda r: ORDRE.get(r.urgence['niveau'], 2))
