from datetime import date, datetime, timedelta

from django.db.models import Count, Q

from appointments.models import RendezVous
from doctors.models import Medecin, Specialite
from schedules.models import Disponibilite, Indisponibilite


def resumer_motif(motif):
    texte = " ".join((motif or "").split())
    if not texte:
        return ""

    mots_importants = [
        mot.strip(".,;:!?()").lower()
        for mot in texte.split()
        if len(mot.strip(".,;:!?()")) >= 5
    ]
    mots_uniques = []
    for mot in mots_importants:
        if mot not in mots_uniques:
            mots_uniques.append(mot)

    resume = texte[:140].rstrip()
    if len(texte) > 140:
        resume += "..."

    if mots_uniques:
        resume += " Mots cles: " + ", ".join(mots_uniques[:5]) + "."
    return resume


def reponse_chatbot_administratif(question):
    texte = (question or "").lower()
    if not texte:
        return ""

    regles = [
        (
            ("annul", "supprim", "absence"),
            "Vous pouvez annuler un rendez-vous depuis Mes rendez-vous tant qu'il est encore futur et non termine.",
        ),
        (
            ("rdv", "rendez", "prendre", "creneau", "horaire"),
            "Choisissez un medecin, selectionnez une date disponible, cliquez sur un creneau libre, puis confirmez le rendez-vous.",
        ),
        (
            ("compte", "connexion", "mot de passe", "inscription"),
            "Utilisez le menu de compte pour vous connecter, creer un compte patient ou reinitialiser votre mot de passe.",
        ),
        (
            ("urgent", "urgence", "grave"),
            "En cas d'urgence medicale reelle, contactez les services d'urgence. L'application aide seulement a organiser les rendez-vous.",
        ),
        (
            ("medecin", "specialite", "specialiste"),
            "L'orientation IA propose une specialite, puis affiche des medecins actifs qui ont des disponibilites.",
        ),
    ]
    for mots, reponse in regles:
        if any(mot in texte for mot in mots):
            return reponse
    return "Je peux vous aider pour la prise de rendez-vous, l'annulation, le compte patient ou le choix d'un medecin."


def prochains_creneaux_medecin(medecin, limite=2, jours=14):
    creneaux = []
    today = date.today()
    for offset in range(jours):
        jour_date = today + timedelta(days=offset)
        indisponible = Indisponibilite.objects.filter(
            medecin=medecin,
            date_debut__lte=jour_date,
            date_fin__gte=jour_date,
        ).exists()
        if indisponible:
            continue

        dispos = Disponibilite.objects.filter(
            medecin=medecin,
            jour=jour_date.weekday(),
            est_active=True,
        ).order_by("heure_debut")
        rdv_pris = set(
            RendezVous.objects.filter(medecin=medecin, date=jour_date)
            .exclude(statut=RendezVous.STATUT_ANNULE)
            .values_list("heure", flat=True)
        )
        for dispo in dispos:
            current = datetime.combine(jour_date, dispo.heure_debut)
            end = datetime.combine(jour_date, dispo.heure_fin)
            while current + timedelta(minutes=dispo.duree_rdv) <= end:
                heure = current.time()
                if heure not in rdv_pris:
                    creneaux.append({"date": jour_date, "heure": heure})
                    if len(creneaux) >= limite:
                        return creneaux
                current += timedelta(minutes=dispo.duree_rdv)
    return creneaux


def recommander_medecins_disponibles(specialite_nom, limite=3):
    try:
        specialite = Specialite.objects.get(nom__icontains=specialite_nom.split()[0])
        medecins = Medecin.objects.filter(specialites=specialite, est_actif=True)
    except (Specialite.DoesNotExist, IndexError):
        medecins = Medecin.objects.filter(est_actif=True)

    medecins = (
        medecins.select_related("utilisateur")
        .prefetch_related("specialites")
        .annotate(
            nb_dispos=Count(
                "disponibilites",
                filter=Q(disponibilites__est_active=True),
            ),
            nb_rdv=Count(
                "rendez_vous_medecin",
                filter=~Q(rendez_vous_medecin__statut=RendezVous.STATUT_ANNULE),
            ),
        )
        .order_by("-nb_dispos", "nb_rdv", "utilisateur__last_name")[:limite]
    )

    recommandations = []
    for medecin in medecins:
        recommandations.append({
            "medecin": medecin,
            "prochains_creneaux": prochains_creneaux_medecin(medecin, limite=2),
        })
    return recommandations


def creneaux_les_plus_demandes(limite=5):
    return list(
        RendezVous.objects.exclude(statut=RendezVous.STATUT_ANNULE)
        .values("heure")
        .annotate(nb=Count("id"))
        .order_by("-nb", "heure")[:limite]
    )
