from django import forms
from django.contrib.auth.models import User
from .models import Client

from django.contrib.auth.forms import AuthenticationForm

class ClientRegistrationForm(forms.Form):
    username = forms.CharField(max_length=150, label="Nom d'utilisateur")
    telephone = forms.CharField(max_length=15, label="Téléphone")
    adresse = forms.CharField(max_length=255, required=False, label="Adresse")

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom d'utilisateur existe déjà.")
        return username

    def clean_telephone(self):
        telephone = self.cleaned_data['telephone']
        if Client.objects.filter(telephone=telephone).exists():
            raise forms.ValidationError("Ce numéro est déjà utilisé.")
        return telephone

class ClientLoginForm(AuthenticationForm):
    username = forms.CharField(max_length=150, label="Nom d'utilisateur")
    password = forms.CharField(widget=forms.PasswordInput, label="Mot de passe")
