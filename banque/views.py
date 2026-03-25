from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from .forms import ClientRegistrationForm, ClientLoginForm
from .models import Client, CompteBancaire, Transaction
import string, random


def generate_temp_password(length=8):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


@staff_member_required
def register_client(request):
    if request.method == 'POST':
        form = ClientRegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            telephone = form.cleaned_data['telephone']
            adresse = form.cleaned_data['adresse']

            temp_password = generate_temp_password()
            user = User.objects.create_user(username=username, password=temp_password)
            Client.objects.create(user=user, telephone=telephone, adresse=adresse)

            messages.success(request, f"Client {username} créé avec succès (mot de passe : {temp_password})")
            return redirect('register_client')
    else:
        form = ClientRegistrationForm()
    return render(request, 'insert_client.html', {'form': form})


def client_login(request):
    if request.method == "POST":
        form = ClientLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Bienvenue {username} 👋")
                return redirect('home')
            else:
                messages.error(request, "Nom d'utilisateur ou mot de passe incorrect.")
    else:
        form = ClientLoginForm()
    return render(request, 'login.html', {'form': form})


@login_required
def client_dashboard(request):
    client = request.user.client
    comptes = client.comptes.all()
    return render(request, 'home.html', {'client': client, 'comptes': comptes})


@login_required
def client_logout(request):
    logout(request)
    messages.info(request, "Déconnexion réussie 👋")
    return redirect('client_login')


@login_required
def transaction_view(request):
    client = request.user.client
    comptes = client.comptes.all()

    if request.method == 'POST':
        type_transaction = request.POST.get('type')
        montant = float(request.POST.get('montant', 0))
        expediteur_id = request.POST.get('expediteur')
        recepteur_id = request.POST.get('recepteur')

        expediteur = CompteBancaire.objects.filter(id=expediteur_id).first()
        recepteur = CompteBancaire.objects.filter(id=recepteur_id).first()

        if montant <= 0:
            messages.error(request, "Le montant doit être supérieur à 0.")
            return redirect('transaction_view')

        if type_transaction == 'depot' and recepteur:
            recepteur.deposer(montant)
            messages.success(request, f"Dépôt de {montant} Ar réussi ✅")

        elif type_transaction == 'retrait' and expediteur:
            if expediteur.retirer(montant):
                messages.success(request, f"Retrait de {montant} Ar effectué ✅")
            else:
                messages.error(request, "Solde insuffisant ❌")

        elif type_transaction == 'transfert' and expediteur and recepteur:
            if expediteur.transferer(recepteur, montant):
                messages.success(request, f"Transfert de {montant} Ar réussi ✅")
            else:
                messages.error(request, "Solde insuffisant pour le transfert ❌")
        else:
            messages.error(request, "Formulaire incomplet ou invalide ❌")

        return redirect('transaction_view')

    transactions = Transaction.objects.filter(
        recepteur__client=client
    ) | Transaction.objects.filter(expediteur__client=client)
    transactions = transactions.order_by('-date_transaction')

    return render(request, 'transaction.html', {
        'transactions': transactions,
        'comptes': comptes
    })
