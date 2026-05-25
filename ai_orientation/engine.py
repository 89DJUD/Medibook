import unicodedata

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def remove_accents(text):
    nfd_form = unicodedata.normalize('NFD', text or '')
    return ''.join(c for c in nfd_form if unicodedata.category(c) != 'Mn')


def normaliser(text):
    return remove_accents(text).lower().strip()


SPECIALITES_KEYWORDS = {
    "Medecine generale": (
        "fievre fatigue grippe infection rhume toux angine malaise consultation "
        "medecin generaliste douleur generale bilan sante prevention vaccin"
    ),
    "Cardiologie": (
        "coeur palpitations douleur thoracique douleur poitrine essoufflement "
        "tachycardie hypertension arythmie infarctus angine tension malaise cardiaque"
    ),
    "Dermatologie": (
        "peau bouton acne eczema psoriasis demangeaison rougeur allergie eruption "
        "cicatrice grain beaute verrue champignon tache cheveux ongles"
    ),
    "Pediatrie": (
        "enfant bebe nourrisson fievre enfant vaccination croissance developpement "
        "pediatre pediatrie adolescent"
    ),
    "Gynecologie": (
        "regles cycle menstruel grossesse contraception uterus ovaires sein gynecologue "
        "menstruation menopause maternite accouchement pertes vaginales"
    ),
    "Ophtalmologie": (
        "yeux oeil vision vue lunettes myopie hypermetropie cataracte glaucome retine "
        "ophtalmologue brulure oculaire douleur oeil"
    ),
    "Dentisterie": (
        "dent dents dentaire carie gencive machoire douleur dentaire couronne plombage "
        "orthodontie dentiste extraction rage de dent"
    ),
    "ORL": (
        "oreille gorge nez sinusite otite rhinite rhume angine amygdale audition "
        "acouphene vertiges nez bouche laryngite"
    ),
    "Neurologie": (
        "migraine maux de tete cephalee epilepsie convulsion tremblements paralysie "
        "sclerose alzheimer parkinson memoire vertige neurologie engourdissement"
    ),
    "Radiologie": (
        "radio scanner irm echographie imagerie radiographie mammographie os fracture controle image"
    ),
    "Psychiatrie": (
        "suicide suicider me tuer mourir idees noires depression anxiete angoisse "
        "panique stress traumatisme hallucination psychose bipolarite sommeil psychiatrie "
        "psychologue tristesse phobie addiction"
    ),
    "Orthopedie": (
        "os articulation articulations muscle muscles fracture entorse luxation genou "
        "epaule dos hanche traumatisme douleur lombaire orthopedie"
    ),
    "Endocrinologie": (
        "diabete glycemie insuline thyroide hormone hormones surpoids metabolisme "
        "endocrinologie cholesterol"
    ),
    "Gastro-enterologie": (
        "ventre estomac abdominal digestion diarrhee constipation vomissement nausee "
        "foie hepatique reflux brulure estomac colon intestin gastro"
    ),
    "Pneumologie": (
        "poumon respiration respirer asthme toux essoufflement bronchite pneumonie "
        "apnee souffle thorax pneumologie"
    ),
}


REGLES_PRIORITAIRES = [
    ("Psychiatrie", [
        "suicide", "suicider", "me tuer", "me faire du mal", "mourir",
        "idees noires", "idee noire", "depression", "deprime", "angoisse",
        "anxiete", "crise de panique", "hallucination", "addiction",
    ], 0.95),
    ("Cardiologie", [
        "douleur thoracique", "douleurs thoraciques", "douleur poitrine",
        "palpitations", "coeur", "tachycardie", "hypertension",
        "crise cardiaque", "infarctus",
    ], 0.9),
    ("Pneumologie", [
        "difficulte a respirer", "difficultes a respirer", "essoufflement",
        "asthme", "poumon", "bronchite", "toux persistante",
    ], 0.82),
    ("Gynecologie", [
        "grossesse", "enceinte", "regles", "cycle menstruel", "contraception",
        "douleur pelvienne", "pertes vaginales", "accouchement",
    ], 0.86),
    ("Neurologie", [
        "migraine", "maux de tete", "cephalee", "convulsion", "paralysie",
        "tremblements", "perte de memoire", "epilepsie",
    ], 0.86),
    ("Dermatologie", [
        "peau", "boutons", "bouton", "acne", "eczema", "demangeaison",
        "eruption", "rougeur", "tache", "verrue",
    ], 0.84),
    ("Dentisterie", [
        "dent", "dents", "carie", "rage de dent", "gencive", "douleur dentaire",
        "machoire",
    ], 0.86),
    ("Ophtalmologie", [
        "yeux", "oeil", "vision", "vue", "lunettes", "myopie", "douleur oeil",
    ], 0.84),
    ("ORL", [
        "oreille", "gorge", "nez", "sinus", "sinusite", "otite", "acouphene",
        "audition",
    ], 0.82),
    ("Gastro-enterologie", [
        "ventre", "estomac", "douleur abdominale", "diarrhee", "constipation",
        "vomissement", "nausee", "reflux", "foie",
    ], 0.82),
    ("Orthopedie", [
        "fracture", "entorse", "os", "articulation", "genou", "epaule",
        "hanche", "dos", "lombaire",
    ], 0.82),
    ("Endocrinologie", [
        "diabete", "glycemie", "insuline", "thyroide", "hormone", "hormones",
    ], 0.82),
    ("Pediatrie", [
        "enfant", "bebe", "nourrisson", "vaccination enfant", "croissance",
    ], 0.82),
    ("Radiologie", [
        "radio", "scanner", "irm", "echographie", "radiographie", "imagerie",
    ], 0.78),
]


def _score_regles(motif_normalized):
    scores = {specialite: 0.0 for specialite in SPECIALITES_KEYWORDS}
    for specialite, expressions, poids in REGLES_PRIORITAIRES:
        matches = 0
        for expression in expressions:
            if normaliser(expression) in motif_normalized:
                matches += 1
        if matches:
            scores[specialite] = min(1.0, poids + (matches - 1) * 0.03)
    return scores


def recommander_specialite(motif_patient, n_resultats=3):
    motif_normalized = normaliser(motif_patient)
    if not motif_normalized:
        return [{'specialite': 'Medecine generale', 'score': 0}]

    corpus = [normaliser(keywords) for keywords in SPECIALITES_KEYWORDS.values()]
    noms = list(SPECIALITES_KEYWORDS.keys())

    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(corpus)

    motif_vec = vectorizer.transform([motif_normalized])
    similarites = cosine_similarity(motif_vec, tfidf_matrix).flatten()

    motif_terms = set(motif_normalized.split())
    for index, keywords in enumerate(corpus):
        keyword_terms = {term for term in keywords.split() if len(term) > 3}
        exact_matches = motif_terms.intersection(keyword_terms)
        if exact_matches:
            similarites[index] += min(0.25, len(exact_matches) * 0.08)

    scores_regles = _score_regles(motif_normalized)
    scores = []
    for index, nom in enumerate(noms):
        score_tfidf = float(similarites[index])
        score = max(score_tfidf, scores_regles.get(nom, 0.0))
        scores.append(min(score, 1.0))

    top_indices = np.argsort(scores)[::-1][:n_resultats]
    resultats = [
        {'specialite': noms[i], 'score': round(float(scores[i]), 3)}
        for i in top_indices
        if scores[i] > 0.001
    ]
    if not resultats:
        resultats = [{'specialite': 'Medecine generale', 'score': 0}]
    return resultats
