from django.contrib import admin
from .models import Cliente

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'cpf', 'celular', 'cidade')
    search_fields = ('nome', 'apelido', 'cpf', 'email')
    list_filter = ('cidade', 'bairro')
    ordering = ('id',)
