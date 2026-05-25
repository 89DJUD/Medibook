from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User
from doctors.models import Medecin, Specialite


class InscriptionForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True, label="Prénom")
    last_name = forms.CharField(max_length=50, required=True, label="Nom")
    email = forms.EmailField(required=True, label="Email")
    telephone = forms.CharField(max_length=20, required=False, label="Téléphone")
    date_naissance = forms.DateField(
        required=False,
        label="Date de naissance",
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'telephone',
                  'date_naissance', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.ROLE_PATIENT
        if commit:
            user.save()
        return user


class InscriptionMedecinForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True, label="Prenom")
    last_name = forms.CharField(max_length=50, required=True, label="Nom")
    email = forms.EmailField(required=True, label="Email")
    telephone = forms.CharField(max_length=20, required=False, label="Telephone personnel")
    specialites = forms.ModelMultipleChoiceField(
        queryset=Specialite.objects.all(),
        required=True,
        label="Specialites",
        widget=forms.CheckboxSelectMultiple,
    )
    photo_profil = forms.ImageField(required=False, label="Photo professionnelle")
    telephone_pro = forms.CharField(max_length=20, required=True, label="Telephone professionnel")
    adresse_cabinet = forms.CharField(required=True, label="Adresse du cabinet", widget=forms.Textarea(attrs={'rows': 2}))
    description = forms.CharField(required=False, label="Presentation", widget=forms.Textarea(attrs={'rows': 3}))
    annees_experience = forms.IntegerField(min_value=0, required=True, label="Annees d'experience")
    numero_ordre = forms.CharField(max_length=50, required=False, label="Numero d'ordre")
    tarif_consultation = forms.DecimalField(max_digits=8, decimal_places=2, min_value=0, required=True, label="Tarif de consultation")

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'telephone', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.ROLE_MEDECIN
        if commit:
            user.save()
            medecin = Medecin.objects.create(
                utilisateur=user,
                photo_profil=self.cleaned_data.get('photo_profil'),
                telephone_pro=self.cleaned_data['telephone_pro'],
                adresse_cabinet=self.cleaned_data['adresse_cabinet'],
                description=self.cleaned_data.get('description', ''),
                annees_experience=self.cleaned_data['annees_experience'],
                numero_ordre=self.cleaned_data.get('numero_ordre', ''),
                tarif_consultation=self.cleaned_data['tarif_consultation'],
                est_actif=True,
            )
            medecin.specialites.set(self.cleaned_data['specialites'])
        return user


class ConnexionForm(AuthenticationForm):
    username = forms.CharField(label="Nom d'utilisateur ou Email")


class ProfilUtilisateurForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'telephone', 'date_naissance', 'photo']
        widgets = {
            'date_naissance': forms.DateInput(attrs={'type': 'date'}),
        }
