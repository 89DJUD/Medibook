from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone
from datetime import date, timedelta
from appointments.models import RendezVous
from doctors.models import Medecin, Specialite
from accounts.models import User
from notifications.models import Notification
from ai_orientation.urgence import analyser_urgences_liste


@login_required
def accueil(request):
    user = request.user
    if user.is_admin():
        return redirect('dashboard:admin')
    elif user.is_medecin():
        return redirect('dashboard:medecin')
    else:
        return redirect('dashboard:patient')


@login_required
def dashboard_patient(request):
    user = request.user
    today = date.today()
    # Auto-expiration des RDV passés
    RendezVous.expirer_passes()
    rdv_futurs = RendezVous.objects.filter(
        patient=user, date__gte=today
    ).exclude(statut=RendezVous.STATUT_ANNULE).order_by('date', 'heure')[:5]
    rdv_passes = RendezVous.objects.filter(
        patient=user, date__lt=today
    ).order_by('-date')[:5]
    rdv_annules = RendezVous.objects.filter(
        patient=user, statut=RendezVous.STATUT_ANNULE
    ).order_by('-date')[:3]
    notifications = Notification.objects.filter(utilisateur=user, est_lue=False)[:5]
    return render(request, 'dashboard/patient.html', {
        'rdv_futurs': rdv_futurs,
        'rdv_passes': rdv_passes,
        'rdv_annules': rdv_annules,
        'notifications': notifications,
    })


@login_required
def dashboard_medecin(request):
    if not request.user.is_medecin():
        return redirect('dashboard:patient')
    try:
        medecin = request.user.profil_medecin
    except Exception:
        return redirect('dashboard:patient')
    today = date.today()
    # Auto-expiration des RDV passés
    RendezVous.expirer_passes()

    rdv_jour_qs = list(RendezVous.objects.filter(
        medecin=medecin, date=today
    ).exclude(statut=RendezVous.STATUT_ANNULE).order_by('heure'))

    # IA : classification automatique urgence pour les RDV du jour
    rdv_jour = analyser_urgences_liste(rdv_jour_qs)

    rdv_semaine = RendezVous.objects.filter(
        medecin=medecin,
        date__gte=today,
        date__lte=today + timedelta(days=6)
    ).exclude(statut=RendezVous.STATUT_ANNULE).order_by('date', 'heure')

    total_rdv = RendezVous.objects.filter(medecin=medecin).count()
    rdv_confirmes = RendezVous.objects.filter(medecin=medecin, statut=RendezVous.STATUT_CONFIRME).count()
    rdv_annules = RendezVous.objects.filter(medecin=medecin, statut=RendezVous.STATUT_ANNULE).count()
    rdv_absents = RendezVous.objects.filter(medecin=medecin, statut=RendezVous.STATUT_ABSENT).count()
    rdv_absents_recents = RendezVous.objects.filter(
        medecin=medecin, statut=RendezVous.STATUT_ABSENT
    ).order_by('-date', '-heure')[:5]
    notifications = Notification.objects.filter(utilisateur=request.user, est_lue=False)[:5]

    # IA : créneaux les plus demandés (top 5 heures)
    creneaux_populaires = list(
        RendezVous.objects.filter(medecin=medecin)
        .exclude(statut=RendezVous.STATUT_ANNULE)
        .values('heure')
        .annotate(nb=Count('id'))
        .order_by('-nb')[:5]
    )

    return render(request, 'dashboard/medecin.html', {
        'medecin': medecin,
        'rdv_jour': rdv_jour,
        'rdv_semaine': rdv_semaine,
        'total_rdv': total_rdv,
        'rdv_confirmes': rdv_confirmes,
        'rdv_annules': rdv_annules,
        'rdv_absents': rdv_absents,
        'rdv_absents_recents': rdv_absents_recents,
        'notifications': notifications,
        'creneaux_populaires': creneaux_populaires,
    })


@login_required
def dashboard_admin(request):
    if not request.user.is_admin():
        return redirect('dashboard:patient')

    total_patients = User.objects.filter(role='patient').count()
    total_medecins = Medecin.objects.count()
    total_rdv = RendezVous.objects.count()
    total_rdv_actifs = RendezVous.objects.exclude(statut=RendezVous.STATUT_ANNULE).count()

    rdv_par_statut = {
        'attente': RendezVous.objects.filter(statut=RendezVous.STATUT_ATTENTE).count(),
        'confirme': RendezVous.objects.filter(statut=RendezVous.STATUT_CONFIRME).count(),
        'annule': RendezVous.objects.filter(statut=RendezVous.STATUT_ANNULE).count(),
        'termine': RendezVous.objects.filter(statut=RendezVous.STATUT_TERMINE).count(),
    }

    # Top médecins les plus sollicités
    medecins_top = list(Medecin.objects.select_related('utilisateur').annotate(
        nb_rdv=Count(
            'rendez_vous_medecin',
            filter=~Q(rendez_vous_medecin__statut=RendezVous.STATUT_ANNULE),
        )
    ).order_by('-nb_rdv', 'utilisateur__last_name')[:5])

    # Top spécialités les plus demandées
    specialites_top = list(Specialite.objects.annotate(
        nb_rdv=Count(
            'rendezvous',
            filter=~Q(rendezvous__statut=RendezVous.STATUT_ANNULE),
        )
    ).order_by('-nb_rdv', 'nom')[:5])

    max_medecin_rdv = max([m.nb_rdv for m in medecins_top] or [0])
    max_specialite_rdv = max([s.nb_rdv for s in specialites_top] or [0])
    for m in medecins_top:
        m.pourcentage = int((m.nb_rdv / max_medecin_rdv) * 100) if max_medecin_rdv else 0
    for s in specialites_top:
        s.pourcentage = int((s.nb_rdv / max_specialite_rdv) * 100) if max_specialite_rdv else 0

    # IA — Analyse des annulations et absences
    nb_annules = rdv_par_statut['annule']
    nb_absents = RendezVous.objects.filter(statut=RendezVous.STATUT_ABSENT).count()
    taux_annulation = round((nb_annules / total_rdv * 100), 1) if total_rdv else 0

    # Médecins avec le plus d'annulations
    medecins_annulations = list(
        Medecin.objects.select_related('utilisateur').annotate(
            nb_annules=Count(
                'rendez_vous_medecin',
                filter=Q(rendez_vous_medecin__statut=RendezVous.STATUT_ANNULE),
            )
        ).filter(nb_annules__gt=0).order_by('-nb_annules')[:5]
    )

    # Annulations par jour de la semaine (0=lundi … 6=dimanche)
    JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
    annulations_par_jour_qs = (
        RendezVous.objects.filter(statut=RendezVous.STATUT_ANNULE)
        .values('date')
        .annotate(nb=Count('id'))
    )
    annulations_par_jour = [0] * 7
    for row in annulations_par_jour_qs:
        annulations_par_jour[row['date'].weekday()] += row['nb']
    annulations_semaine = [
        {'jour': JOURS[i], 'nb': annulations_par_jour[i]}
        for i in range(7)
    ]
    max_annul_jour = max(annulations_par_jour) or 1

    # IA — Créneaux les plus demandés (global)
    creneaux_demandes = list(
        RendezVous.objects.exclude(statut=RendezVous.STATUT_ANNULE)
        .values('heure')
        .annotate(nb=Count('id'))
        .order_by('-nb')[:6]
    )
    max_creneau = max([c['nb'] for c in creneaux_demandes] or [1])
    for c in creneaux_demandes:
        c['pourcentage'] = int(c['nb'] / max_creneau * 100)

    return render(request, 'dashboard/admin.html', {
        'total_patients': total_patients,
        'total_medecins': total_medecins,
        'total_rdv': total_rdv,
        'total_rdv_actifs': total_rdv_actifs,
        'rdv_par_statut': rdv_par_statut,
        'medecins_top': medecins_top,
        'specialites_top': specialites_top,
        # Analyse IA annulations
        'nb_annules': nb_annules,
        'nb_absents': nb_absents,
        'taux_annulation': taux_annulation,
        'medecins_annulations': medecins_annulations,
        'annulations_semaine': annulations_semaine,
        'max_annul_jour': max_annul_jour,
        # Créneaux les plus demandés
        'creneaux_demandes': creneaux_demandes,
    })
