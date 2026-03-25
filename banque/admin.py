from django.contrib import admin
from .models import *
admin.site.register(Client)
admin.site.register(CompteBancaire)
admin.site.register(CarteBancaire)
admin.site.register(Transaction)
