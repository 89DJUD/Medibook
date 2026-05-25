from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone
from datetime import date, timedelta
from appointments.models import RendezVous
from doctors.models import Medecin, Specialite
from accounts.models import User
from notifications.models import Notification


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
    rdv_jour = RendezVous.objects.filter(
        medecin=medecin, date=today
    ).exclude(statut=RendezVous.STATUT_ANNULE).order_by('heure')
    rdv_semaine = RendezVous.objects.filter(
        medecin=medecin,
        date__gte=today,
        date__lte=today + timedelta(days=6)  # timedelta évite le crash fin de mois
    ).exclude(statut=RendezVous.STATUT_ANNULE).order_by('date', 'heure')
    total_rdv = RendezVous.objects.filter(medecin=medecin).count()
    rdv_confirmes = RendezVous.objects.filter(medecin=medecin, statut=RendezVous.STATUT_CONFIRME).count()
    rdv_annules = RendezVous.objects.filter(medecin=medecin, statut=RendezVous.STATUT_ANNULE).count()
    notifications = Notification.objects.filter(utilisateur=request.user, est_lue=False)[:5]
    return render(request, 'dashboard/medecin.html', {
        'medecin': medecin,
        'rdv_jour': rdv_jour,
        'rdv_semaine': rdv_semaine,
        'total_rdv': total_rdv,
        'rdv_confirmes': rdv_confirmes,
        'rdv_annules': rdv_annules,
        'notifications': notifications,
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
    # Top spécialités les plus demandées (via les rendez-vous)
    specialites_top = list(Specialite.objects.annotate(
        nb_rdv=Count(
            'rendezvous',
            filter=~Q(rendezvous__statut=RendezVous.STATUT_ANNULE),
        )
    ).order_by('-nb_rdv', 'nom')[:5])
    max_medecin_rdv = max([medecin.nb_rdv for medecin in medecins_top] or [0])
    max_specialite_rdv = max([specialite.nb_rdv for specialite in specialites_top] or [0])
    for medecin in medecins_top:
        medecin.pourcentage = int((medecin.nb_rdv / max_medecin_rdv) * 100) if max_medecin_rdv else 0
    for specialite in specialites_top:
        specialite.pourcentage = int((specialite.nb_rdv / max_specialite_rdv) * 100) if max_specialite_rdv else 0
    return render(request, 'dashboard/admin.html', {
        'total_patients': total_patients,
        'total_medecins': total_medecins,
        'total_rdv': total_rdv,
        'total_rdv_actifs': total_rdv_actifs,
        'rdv_par_statut': rdv_par_statut,
        'medecins_top': medecins_top,
        'specialites_top': specialites_top,
    })
