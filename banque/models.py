from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
import random
from datetime import date


class Client(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    adresse = models.CharField(max_length=255, blank=True, null=True)
    telephone = models.CharField(max_length=15, unique=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}"


class CompteBancaire(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="comptes")
    numero_compte = models.CharField(max_length=20, unique=True)
    solde = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    type_compte = models.CharField(
        max_length=20,
        choices=[('courant', 'Courant'), ('epargne', 'Épargne')],
        default='courant'
    )
    actif = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.numero_compte} - {self.client.user.username}"

    # Opérations bancaires
    def deposer(self, montant, description="Dépôt"):
        self.solde += montant
        self.save()
        Transaction.objects.create(
            recepteur=self,
            type_transaction="depot",
            montant=montant,
            description=description
        )

    def retirer(self, montant, description="Retrait"):
        if self.solde >= montant:
            self.solde -= montant
            self.save()
            Transaction.objects.create(
                expediteur=self,
                type_transaction="retrait",
                montant=montant,
                description=description
            )
            return True
        return False

    def transferer(self, compte_destination, montant):
        if self.retirer(montant, description=f"Transfert vers {compte_destination.numero_compte}"):
            compte_destination.deposer(montant, description=f"Transfert depuis {self.numero_compte}")
            return True
        return False


class CarteBancaire(models.Model):
    compte = models.OneToOneField(
        CompteBancaire,
        on_delete=models.CASCADE,
        related_name="carte",
        null=True,
        blank=True
    )
    numero_carte = models.CharField(max_length=16, unique=True, blank=True, null=True)
    code_pin = models.CharField(max_length=6)
    date_expiration = models.DateField()
    active = models.BooleanField(default=True)

    def __str__(self):
        return f"Carte {self.numero_carte[-4:]}" if self.numero_carte else "Carte (non assignée)"


class Transaction(models.Model):
    TYPE_CHOICES = [
        ('retrait', 'Retrait'),
        ('depot', 'Dépôt'),
        ('transfert', 'Transfert'),
    ]

    expediteur = models.ForeignKey(
        CompteBancaire,
        on_delete=models.CASCADE,
        related_name='transactions_envoyees',
        null=True, blank=True
    )
    recepteur = models.ForeignKey(
        CompteBancaire,
        on_delete=models.CASCADE,
        related_name='transactions_recues',
        null=True, blank=True
    )
    type_transaction = models.CharField(max_length=10, choices=TYPE_CHOICES)
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    date_transaction = models.DateTimeField(default=timezone.now)
    description = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        if self.type_transaction == "transfert":
            return f"Transfert {self.montant} Ar de {self.expediteur.numero_compte} à {self.recepteur.numero_compte}"
        elif self.type_transaction == "depot":
            return f"Dépôt {self.montant} Ar sur {self.recepteur.numero_compte}"
        else:
            return f"Retrait {self.montant} Ar de {self.expediteur.numero_compte}"


# --- Signaux automatiques ---

def generate_numero_compte():
    numero = ''.join([str(random.randint(0, 9)) for _ in range(12)])
    while CompteBancaire.objects.filter(numero_compte=numero).exists():
        numero = ''.join([str(random.randint(0, 9)) for _ in range(12)])
    return numero


@receiver(post_save, sender=Client)
def creer_compte_automatique_apres_inscription(sender, instance, created, **kwargs):
    if created:
        numero_compte = generate_numero_compte()
        CompteBancaire.objects.create(
            client=instance,
            numero_compte=numero_compte,
            solde=0.00,
            type_compte="courant",
            actif=True
        )


@receiver(post_save, sender=CompteBancaire)
def creer_carte_bancaire_automatique(sender, instance, created, **kwargs):
    if created and instance.type_compte == "courant":
        numero_carte = ''.join([str(random.randint(0, 9)) for _ in range(16)])
        code_pin = ''.join([str(random.randint(0, 9)) for _ in range(4)])
        date_expiration = date.today().replace(year=date.today().year + 4)
        CarteBancaire.objects.create(
            compte=instance,
            numero_carte=numero_carte,
            code_pin=code_pin,
            date_expiration=date_expiration,
            active=True
        )
