from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.http import JsonResponse
from .models import Cliente, Proposta, ItemProposta, Parcela

@login_required(login_url='auth')
def clientes(request):
    query = request.GET.get('q', '')
    if query:
        # Busca por Nome, Apelido ou CPF
        lista_clientes = Cliente.objects.filter(
            Q(nome__icontains=query) |
            Q(apelido__icontains=query) |
            Q(cpf__icontains=query)
        ).order_by('id')
    else:
        lista_clientes = Cliente.objects.all().order_by('id')

    context = {
        'clientes': lista_clientes,
        'query': query,
        'total_registros': lista_clientes.count()
    }
    return render(request, 'clientes/clientes.html', context)


