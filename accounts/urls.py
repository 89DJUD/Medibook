from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'accounts'

urlpatterns = [
    path('inscription/', views.inscription, name='inscription'),
    path('connexion/', views.connexion, name='connexion'),
    path('deconnexion/', views.deconnexion, name='deconnexion'),
    path('profil/', views.mon_profil, name='mon_profil'),

    # Réinitialisation du mot de passe
    path('mot-de-passe-oublie/',
         auth_views.PasswordResetView.as_view(
             template_name='accounts/mot_de_passe_oublie.html',
             email_template_name='accounts/emails/reset_password.html',
             subject_template_name='accounts/emails/reset_password_subject.txt',
         ),
         name='mot_de_passe_oublie'),

    path('mot-de-passe-oublie/envoye/',
         auth_views.PasswordResetDoneView.as_view(
             template_name='accounts/mot_de_passe_oublie_envoye.html',
         ),
         name='password_reset_done'),

    path('reinitialiser/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='accounts/nouveau_mot_de_passe.html',
         ),
         name='password_reset_confirm'),

    path('reinitialiser/termine/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='accounts/mot_de_passe_reinitialise.html',
         ),
         name='password_reset_complete'),
]
