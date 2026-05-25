from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .forms import InscriptionForm, InscriptionMedecinForm, ConnexionForm, ProfilUtilisateurForm
from .models import User


def reinitialiser_mot_de_passe(request):
    """Réinitialisation directe sans email : email → nouveau mot de passe."""

    # Étape 2 : formulaire nouveau mot de passe
    if request.method == 'POST' and 'new_password1' in request.POST:
        user_id = request.session.get('reset_user_id')
        if not user_id:
            messages.error(request, "Session expirée. Recommencez.")
            return redirect('accounts:password_reset')

        p1 = request.POST.get('new_password1', '')
        p2 = request.POST.get('new_password2', '')

        if p1 != p2:
            messages.error(request, "Les mots de passe ne correspondent pas.")
            return render(request, 'accounts/reinitialiser_mdp.html', {'etape': 2})

        if len(p1) < 8:
            messages.error(request, "Le mot de passe doit contenir au moins 8 caractères.")
            return render(request, 'accounts/reinitialiser_mdp.html', {'etape': 2})

        try:
            user = User.objects.get(pk=user_id)
            user.set_password(p1)
            user.save()
            del request.session['reset_user_id']
            messages.success(request, "Mot de passe modifié avec succès ! Connectez-vous.")
            return redirect('accounts:connexion')
        except User.DoesNotExist:
            messages.error(request, "Erreur inattendue. Recommencez.")
            return redirect('accounts:password_reset')

    # Étape 1 : saisie de l'email
    if request.method == 'POST' and 'email' in request.POST:
        email = request.POST.get('email', '').strip()
        try:
            user = User.objects.get(email=email)
            request.session['reset_user_id'] = user.pk
            return render(request, 'accounts/reinitialiser_mdp.html', {'etape': 2})
        except User.DoesNotExist:
            messages.error(request, "Aucun compte trouvé avec cette adresse email.")
            return render(request, 'accounts/reinitialiser_mdp.html', {'etape': 1})

    # GET : réinitialiser la session et afficher étape 1
    request.session.pop('reset_user_id', None)
    return render(request, 'accounts/reinitialiser_mdp.html', {'etape': 1})


def inscription(request):
    if request.user.is_authenticated:
        return redirect('dashboard:accueil')
    if request.method == 'POST':
        form = InscriptionForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            from patients.models import ProfilPatient
            ProfilPatient.objects.create(utilisateur=user)
            login(request, user)
            messages.success(request, f"Bienvenue {user.first_name} ! Votre compte a été créé.")
            return redirect('dashboard:accueil')
    else:
        form = InscriptionForm()
    return render(request, 'accounts/inscription.html', {'form': form})


def inscription_medecin(request):
    if request.user.is_authenticated:
        return redirect('dashboard:accueil')
    if request.method == 'POST':
        form = InscriptionMedecinForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
            login(request, user)
            messages.success(request, f"Bienvenue Dr. {user.get_full_name() or user.username} ! Votre compte medecin a ete cree.")
            return redirect('dashboard:accueil')
    else:
        form = InscriptionMedecinForm()
    return render(request, 'accounts/inscription_medecin.html', {'form': form})


def connexion(request):
    if request.user.is_authenticated:
        return redirect('dashboard:accueil')
    if request.method == 'POST':
        form = ConnexionForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Bonjour {user.first_name or user.username} !")
            return redirect(request.GET.get('next', 'dashboard:accueil'))
        else:
            messages.error(request, "Identifiants incorrects.")
    else:
        form = ConnexionForm()
    return render(request, 'accounts/connexion.html', {'form': form})


def deconnexion(request):
    logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('doctors:home')


@login_required
def mon_profil(request):
    if request.method == 'POST':
        form = ProfilUtilisateurForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour avec succès.")
            return redirect('accounts:mon_profil')
    else:
        form = ProfilUtilisateurForm(instance=request.user)
    return render(request, 'accounts/profil.html', {'form': form})
