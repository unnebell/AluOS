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


@login_required(login_url='auth')
def cliente_novo(request):
    if request.method == 'POST':
        nome = request.POST.get('nome', '').strip()
        cpf = request.POST.get('cpf', '').strip()
        rg = request.POST.get('rg', '').strip()
        email = request.POST.get('email', '').strip()
        celular = request.POST.get('celular', '').strip()
        celular_secundario = request.POST.get('celular_secundario', '').strip()

        # Validações de campos obrigatórios
        if not nome:
            return JsonResponse({'success': False, 'message': 'O campo Nome é obrigatório.'})
        
        if not email and not celular and not celular_secundario:
            return JsonResponse({'success': False, 'message': 'É obrigatório informar pelo menos um meio de contato (E-mail ou Celular).'})

        # Validações de duplicidade (CPF e RG)
        if cpf and Cliente.objects.filter(cpf=cpf).exists():
            return JsonResponse({'success': False, 'message': 'Já existe um cliente cadastrado com este CPF.'})

        if rg and Cliente.objects.filter(rg=rg).exists():
            return JsonResponse({'success': False, 'message': 'Já existe um cliente cadastrado com este RG.'})

        cliente = Cliente.objects.create(
            nome=nome,
            apelido=request.POST.get('apelido', '').strip(),
            rg=rg,
            cpf=cpf,
            cep=request.POST.get('cep', '').strip(),
            cidade=request.POST.get('cidade', '').strip(),
            bairro=request.POST.get('bairro', '').strip(),
            endereco=request.POST.get('endereco', '').strip(),
            numero=request.POST.get('numero', '').strip(),
            referencia=request.POST.get('referencia', '').strip(),
            email=email,
            celular=celular,
            celular_secundario=celular_secundario
        )

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': 'Cliente criado com sucesso!',
                'redirect_url': f'/clientes/{cliente.id}/'
            })
        return redirect('clientes')

    # Caso GET, renderiza a ficha de detalhes vazia
    dummy_cliente = {
        'id': '',
        'nome': '',
        'apelido': '',
        'rg': '',
        'cpf': '',
        'cep': '',
        'cidade': '',
        'bairro': '',
        'endereco': '',
        'numero': '',
        'referencia': '',
        'email': '',
        'celular': '',
        'celular_secundario': ''
    }
    context = {
        'cliente': dummy_cliente,
        'is_new': True
    }
    return render(request, 'clientes/cliente_detalhe.html', context)


