from django.shortcuts import render
from .engine import recommander_specialite
from .urgence import classifier_urgence
from .advanced import (
    creneaux_les_plus_demandes,
    recommander_medecins_disponibles,
    reponse_chatbot_administratif,
    resumer_motif,
)


def orientation(request):
    resultats = []
    motif = ''
    question_admin = ''
    reponse_admin = ''
    resume_motif = ''
    urgence = None
    medecins_recommandes = []
    creneaux_demandes = creneaux_les_plus_demandes()
    if request.method == 'POST':
        motif = request.POST.get('motif', '').strip()
        question_admin = request.POST.get('question_admin', '').strip()
        if motif:
            resultats = recommander_specialite(motif)
            resume_motif = resumer_motif(motif)
            urgence = classifier_urgence(motif)
            if resultats:
                specialite_nom = resultats[0]['specialite']
                medecins_recommandes = recommander_medecins_disponibles(specialite_nom)
        if question_admin:
            reponse_admin = reponse_chatbot_administratif(question_admin)
    return render(request, 'ai_orientation/orientation.html', {
        'motif': motif,
        'question_admin': question_admin,
        'reponse_admin': reponse_admin,
        'resultats': resultats,
        'resume_motif': resume_motif,
        'urgence': urgence,
        'medecins_recommandes': medecins_recommandes,
        'creneaux_demandes': creneaux_demandes,
    })
