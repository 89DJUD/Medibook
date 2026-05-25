from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count, Q
from .models import Medecin, Specialite
from .forms import MedecinForm, RechercheForm
from schedules.models import Disponibilite
from accounts.forms import ProfilUtilisateurForm


def home(request):
    specialites = Specialite.objects.all()[:6]
    medecins = Medecin.objects.filter(est_actif=True).select_related('utilisateur')[:6]
    return render(request, 'home.html', {'specialites': specialites, 'medecins': medecins})


def liste_medecins(request):
    form = RechercheForm(request.GET)
    medecins = Medecin.objects.filter(est_actif=True).select_related('utilisateur').prefetch_related('specialites')
    if form.is_valid():
        q = form.cleaned_data.get('q')
        specialite = form.cleaned_data.get('specialite')
        if q:
            medecins = medecins.filter(
                Q(utilisateur__first_name__icontains=q) |
                Q(utilisateur__last_name__icontains=q) |
                Q(specialites__nom__icontains=q)
            ).distinct()
        if specialite:
            medecins = medecins.filter(specialites=specialite)
    medecins = medecins.annotate(
        moyenne_avis=Avg('rendez_vous_medecin__avis__note'),
        nb_avis=Count('rendez_vous_medecin__avis'),
    )
    specialites = Specialite.objects.all()
    return render(request, 'doctors/liste.html', {
        'medecins': medecins,
        'form': form,
        'specialites': specialites,
    })


def detail_medecin(request, pk):
    medecin = get_object_or_404(Medecin, pk=pk, est_actif=True)
    disponibilites = Disponibilite.objects.filter(medecin=medecin, est_active=True)
    avis = medecin.rendez_vous_medecin.filter(
        avis__isnull=False, statut='termine'
    ).select_related('avis', 'patient')
    stats_avis = avis.aggregate(
        moyenne=Avg('avis__note'),
        total=Count('avis'),
    )
    avis_possible_rdv = None
    if request.user.is_authenticated and request.user.is_patient():
        from appointments.models import RendezVous
        avis_possible_rdv = RendezVous.objects.filter(
            medecin=medecin,
            patient=request.user,
            statut=RendezVous.STATUT_TERMINE,
            avis__isnull=True,
        ).order_by('-date', '-heure').first()
    return render(request, 'doctors/detail.html', {
        'medecin': medecin,
        'disponibilites': disponibilites,
        'avis': avis,
        'stats_avis': stats_avis,
        'avis_possible_rdv': avis_possible_rdv,
    })


def liste_specialites(request):
    specialites = Specialite.objects.all()
    return render(request, 'doctors/specialites.html', {'specialites': specialites})


@login_required
def mon_profil_medecin(request):
    if not request.user.is_medecin():
        messages.error(request, "Accès réservé aux médecins.")
        return redirect('dashboard:accueil')
    medecin = get_object_or_404(Medecin, utilisateur=request.user)
    if request.method == 'POST':
        form = MedecinForm(request.POST, instance=medecin)
        user_form = ProfilUtilisateurForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid() and user_form.is_valid():
            user_form.save()
            form.save()
            messages.success(request, "Profil médecin mis à jour.")
            return redirect('doctors:mon_profil_medecin')
    else:
        form = MedecinForm(instance=medecin)
        user_form = ProfilUtilisateurForm(instance=request.user)
    return render(request, 'doctors/profil_medecin.html', {
        'form': form,
        'user_form': user_form,
        'medecin': medecin,
    })
