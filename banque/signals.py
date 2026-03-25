from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Client, CompteBancaire, generate_numero_compte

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
