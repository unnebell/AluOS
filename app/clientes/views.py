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


@login_required(login_url='auth')
def cliente_detalhe(request):
    # A URL passa cliente_id, vamos declarar o parâmetro abaixo
    pass


# Sobrescrevendo a assinatura acima para lidar com a rota do Django
@login_required(login_url='auth')
def cliente_detalhe(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)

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
        if cpf and Cliente.objects.filter(cpf=cpf).exclude(id=cliente.id).exists():
            return JsonResponse({'success': False, 'message': 'Já existe outro cliente cadastrado com este CPF.'})

        if rg and Cliente.objects.filter(rg=rg).exclude(id=cliente.id).exists():
            return JsonResponse({'success': False, 'message': 'Já existe outro cliente cadastrado com este RG.'})

        # Captura os dados do formulário e atualiza
        cliente.nome = nome
        cliente.apelido = request.POST.get('apelido', '').strip()
        cliente.rg = rg
        cliente.cpf = cpf
        
        # Endereço
        cliente.cep = request.POST.get('cep', '').strip()
        cliente.cidade = request.POST.get('cidade', '').strip()
        cliente.bairro = request.POST.get('bairro', '').strip()
        cliente.endereco = request.POST.get('endereco', '').strip()
        cliente.numero = request.POST.get('numero', '').strip()
        cliente.referencia = request.POST.get('referencia', '').strip()
        
        # Contatos
        cliente.email = email
        cliente.celular = celular
        cliente.celular_secundario = celular_secundario
        
        cliente.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': 'Cliente salvo com sucesso!'})
        return redirect('clientes')

    is_new = request.GET.get('new') == 'true' or cliente.nome == 'Novo Cliente'
    context = {
        'cliente': cliente,
        'is_new': is_new
    }
    return render(request, 'clientes/cliente_detalhe.html', context)


@login_required(login_url='auth')
def validar_campo(request):
    campo = request.GET.get('campo', '')
    valor = request.GET.get('valor', '').strip()
    cliente_id = request.GET.get('cliente_id', '')

    if not valor:
        return JsonResponse({'existe': False})

    existe = False
    if campo == 'cpf':
        qs = Cliente.objects.filter(cpf=valor)
        if cliente_id:
            qs = qs.exclude(id=cliente_id)
        existe = qs.exists()
    elif campo == 'email':
        qs = Cliente.objects.filter(email=valor)
        if cliente_id:
            qs = qs.exclude(id=cliente_id)
        existe = qs.exists()

    return JsonResponse({'existe': existe})


@login_required(login_url='auth')
def cliente_excluir(request, cliente_id):
    if request.method == 'POST':
        cliente = get_object_or_404(Cliente, id=cliente_id)
        cliente.delete()
        return JsonResponse({'success': True, 'message': 'Cliente excluído com sucesso!'})
    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
def cliente_propostas(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)
    
    # Se o cliente não tem propostas no banco ou tem dados antigos, limpamos para recriar com as categorias corretas
    propostas_existentes = Proposta.objects.filter(cliente=cliente)
    tem_dados_antigos = False
    if propostas_existentes.exists():
        for p in propostas_existentes:
            if p.status == 'Fechada' and not p.data_aceite:
                tem_dados_antigos = True
                break
            for item in p.itens.all():
                if item.nome not in ['Esquadrias', 'Pele de vidro', 'Guarda corpo']:
                    tem_dados_antigos = True
                    break
            if tem_dados_antigos:
                break

    if not propostas_existentes.exists() or tem_dados_antigos:
        propostas_existentes.delete() # Deleta antigas
        
        # Proposta 1: Fechada com progresso (Em dia)
        p1 = Proposta.objects.create(
            cliente=cliente,
            codigo='000K_26',
            status='Fechada',
            valor_total=8500.00,
            forma_pagamento='Parcelado 5x',
            parcelas_pagas=3,
            total_parcelas=5,
            data_aceite='2026-05-10',
            prazo_material='2026-06-15',
            prazo_instalacao='2026-07-20',
            data_final='2026-08-30',
            data_primeiro_pagamento='2026-05-15',
            desconto=500.00,
            pagamento_atrasado=False
        )
        ItemProposta.objects.create(proposta=p1, nome='Esquadrias', status='Pendente')
        ItemProposta.objects.create(proposta=p1, nome='Pele de vidro', status='Pendente')
        ItemProposta.objects.create(proposta=p1, nome='Guarda corpo', status='Pendente')

        # Proposta 2: Em análise
        p2 = Proposta.objects.create(
            cliente=cliente,
            codigo='002S_26',
            status='Em análise',
            valor_total=3200.00,
            forma_pagamento='A combinar',
            parcelas_pagas=0,
            total_parcelas=1,
            desconto=0.00,
            pagamento_atrasado=False
        )
        ItemProposta.objects.create(proposta=p2, nome='Esquadrias', status='Pendente')

        # Proposta 3: Não fechada
        p3 = Proposta.objects.create(
            cliente=cliente,
            codigo='003X_26',
            status='Não fechada',
            valor_total=4800.00,
            forma_pagamento='-',
            parcelas_pagas=0,
            total_parcelas=1,
            desconto=0.00,
            pagamento_atrasado=False
        )
        ItemProposta.objects.create(proposta=p3, nome='Pele de vidro', status='Pendente')

        # Proposta 4: Fechada com atraso
        p4 = Proposta.objects.create(
            cliente=cliente,
            codigo='004Y_26',
            status='Fechada',
            valor_total=12000.00,
            forma_pagamento='Parcelado 10x',
            parcelas_pagas=2,
            total_parcelas=10,
            data_aceite='2026-04-01',
            prazo_material='2026-05-10',
            prazo_instalacao='2026-06-15',
            data_final='2026-10-01',
            data_primeiro_pagamento='2026-04-05',
            desconto=1200.00,
            pagamento_atrasado=True
        )
        ItemProposta.objects.create(proposta=p4, nome='Esquadrias', status='Executado')
        ItemProposta.objects.create(proposta=p4, nome='Guarda corpo', status='Pendente')

        # Recarrega a query
        propostas_existentes = Proposta.objects.filter(cliente=cliente)

    # Cálculo dos KPIs
    total_propostas = propostas_existentes.count()
    fechadas = propostas_existentes.filter(status='Fechada').count()
    em_aberto = propostas_existentes.filter(status='Em análise').count()
    
    # Cálculo das pendências financeiras (quanto falta pagar nas fechadas)
    pendencias_financeiras = 0.00
    for p in propostas_existentes.filter(status='Fechada'):
        if p.total_parcelas > 0:
            valor_por_parcela = p.valor_total / p.total_parcelas
            falta_pagar = valor_por_parcela * (p.total_parcelas - p.parcelas_pagas)
            pendencias_financeiras += float(falta_pagar)

    # Helper function to add months
    import datetime
    import json
    def add_months(sourcedate, months):
        if not sourcedate:
            return datetime.date.today()
        if isinstance(sourcedate, str):
            try:
                sourcedate = datetime.datetime.strptime(sourcedate, '%Y-%m-%d').date()
            except:
                sourcedate = datetime.date.today()
        month = sourcedate.month - 1 + months
        year = sourcedate.year + month // 12
        month = month % 12 + 1
        day = min(sourcedate.day, [31,
            29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month-1])
        return datetime.date(year, month, day)

    # Processamento adicional para progresso visual no template
    propostas_detalhadas = []
    for p in propostas_existentes:
        # Garante geração das parcelas para propostas fechadas
        if p.status == 'Fechada':
            if p.parcelas.count() != p.total_parcelas:
                # Recria para alinhar com o total_parcelas
                p.parcelas.all().delete()
                venc_base = p.data_primeiro_pagamento or datetime.date.today()
                valor_parcela = p.valor_total / p.total_parcelas
                for i in range(1, p.total_parcelas + 1):
                    venc = add_months(venc_base, i - 1)
                    paga = i <= p.parcelas_pagas
                    data_pagto = venc if paga else None
                    Parcela.objects.create(
                        proposta=p,
                        numero=i,
                        valor=valor_parcela,
                        data_vencimento=venc,
                        paga=paga,
                        data_pagamento=data_pagto
                    )

        # Serializa parcelas para o modal
        parcelas_list = []
        for parc in p.parcelas.all():
            parcelas_list.append({
                'id': parc.id,
                'numero': parc.numero,
                'valor': float(parc.valor),
                'data_vencimento': parc.data_vencimento.strftime('%Y-%m-%d') if parc.data_vencimento else '',
                'data_vencimento_br': parc.data_vencimento.strftime('%d/%m/%Y') if parc.data_vencimento else '',
                'paga': parc.paga,
                'data_pagamento': parc.data_pagamento.strftime('%Y-%m-%d') if parc.data_pagamento else '',
                'data_pagamento_br': parc.data_pagamento.strftime('%d/%m/%Y') if parc.data_pagamento else '',
                'comprovante_url': parc.comprovante.url if parc.comprovante else ''
            })
        json_parcelas = json.dumps(parcelas_list)

        # Calcula porcentagem paga
        if p.total_parcelas > 0:
            porcentagem_paga = int((p.parcelas_pagas / p.total_parcelas) * 100)
            valor_pago = (p.valor_total / p.total_parcelas) * p.parcelas_pagas
            valor_restante = p.valor_total - valor_pago
            parcelas_restantes = p.total_parcelas - p.parcelas_pagas
            valor_parcela = p.valor_total / p.total_parcelas
        else:
            porcentagem_paga = 0
            valor_pago = 0.00
            valor_restante = p.valor_total
            parcelas_restantes = 0
            valor_parcela = 0.00
            
        propostas_detalhadas.append({
            'obj': p,
            'porcentagem_paga': porcentagem_paga,
            'valor_pago': valor_pago,
            'valor_restante': valor_restante,
            'parcelas_restantes': parcelas_restantes,
            'valor_parcela': valor_parcela,
            'itens': p.itens.all(),
            'json_parcelas': json_parcelas
        })

    context = {
        'cliente': cliente,
        'propostas': propostas_detalhadas,
        'kpis': {
            'total': total_propostas,
            'fechadas': fechadas,
            'em_aberto': em_aberto,
            'pendencias_financeiras': pendencias_financeiras
        }
    }
    return render(request, 'clientes/cliente_propostas.html', context)


@login_required(login_url='auth')
def editar_proposta(request, proposta_id):
    import datetime
    def add_months(sourcedate, months):
        if not sourcedate:
            return datetime.date.today()
        if isinstance(sourcedate, str):
            try:
                sourcedate = datetime.datetime.strptime(sourcedate, '%Y-%m-%d').date()
            except:
                sourcedate = datetime.date.today()
        month = sourcedate.month - 1 + months
        year = sourcedate.year + month // 12
        month = month % 12 + 1
        day = min(sourcedate.day, [31,
            29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month-1])
        return datetime.date(year, month, day)

    if request.method == 'POST':
        proposta = get_object_or_404(Proposta, id=proposta_id)
        
        status = request.POST.get('status')
        valor_total = request.POST.get('valor_total')
        desconto = request.POST.get('desconto')
        total_parcelas = request.POST.get('total_parcelas')
        parcelas_pagas = request.POST.get('parcelas_pagas')
        forma_pagamento = request.POST.get('forma_pagamento')
        
        # Prazos e Datas
        data_aceite = request.POST.get('data_aceite') or None
        prazo_material = request.POST.get('prazo_material') or None
        prazo_instalacao = request.POST.get('prazo_instalacao') or None
        data_final = request.POST.get('data_final') or None
        data_primeiro_pagamento = request.POST.get('data_primeiro_pagamento') or None
        
        pagamento_atrasado = request.POST.get('pagamento_atrasado') == 'true'

        try:
            if status:
                proposta.status = status
            if valor_total is not None:
                proposta.valor_total = float(valor_total.replace(',', '.'))
            if desconto is not None:
                proposta.desconto = float(desconto.replace(',', '.'))
            if total_parcelas is not None:
                proposta.total_parcelas = int(total_parcelas)
            if parcelas_pagas is not None:
                proposta.parcelas_pagas = int(parcelas_pagas)
            if forma_pagamento is not None:
                proposta.forma_pagamento = forma_pagamento
                
            proposta.data_aceite = data_aceite
            proposta.prazo_material = prazo_material
            proposta.prazo_instalacao = prazo_instalacao
            proposta.data_final = data_final
            proposta.data_primeiro_pagamento = data_primeiro_pagamento
            proposta.pagamento_atrasado = pagamento_atrasado
            
            proposta.save()

            # Força a atualização/regeneração das parcelas se for Fechada
            if proposta.status == 'Fechada':
                proposta.parcelas.all().delete()
                venc_base = proposta.data_primeiro_pagamento or datetime.date.today()
                valor_parcela = proposta.valor_total / proposta.total_parcelas
                for i in range(1, proposta.total_parcelas + 1):
                    venc = add_months(venc_base, i - 1)
                    paga = i <= proposta.parcelas_pagas
                    data_pagto = venc if paga else None
                    Parcela.objects.create(
                        proposta=proposta,
                        numero=i,
                        valor=valor_parcela,
                        data_vencimento=venc,
                        paga=paga,
                        data_pagamento=data_pagto
                    )

            return JsonResponse({'success': True, 'message': 'Proposta updated com sucesso!'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
def pagar_parcela(request, parcela_id):
    if request.method == 'POST':
        parcela = get_object_or_404(Parcela, id=parcela_id)
        data_pagamento = request.POST.get('data_pagamento')
        comprovante = request.FILES.get('comprovante')

        if not data_pagamento:
            return JsonResponse({'success': False, 'message': 'A data de pagamento é obrigatória.'})

        try:
            parcela.paga = True
            parcela.data_pagamento = data_pagamento
            if comprovante:
                parcela.comprovante = comprovante
            parcela.save()

            # Recalcula a proposta pai
            proposta = parcela.proposta
            proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            proposta.save()

            return JsonResponse({
                'success': True,
                'message': f'Parcela {parcela.numero} paga com sucesso!',
                'parcelas_pagas': proposta.parcelas_pagas
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
def estornar_parcela(request, parcela_id):
    if request.method == 'POST':
        parcela = get_object_or_404(Parcela, id=parcela_id)
        try:
            parcela.paga = False
            parcela.data_pagamento = None
            if parcela.comprovante:
                parcela.comprovante = None
            parcela.save()

            # Recalcula a proposta pai
            proposta = parcela.proposta
            proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            proposta.save()

            return JsonResponse({
                'success': True,
                'message': f'Estorno da parcela {parcela.numero} realizado com sucesso!',
                'parcelas_pagas': proposta.parcelas_pagas
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
def excluir_proposta(request, proposta_id):
    if request.method == 'POST':
        proposta = get_object_or_404(Proposta, id=proposta_id)
        try:
            codigo = proposta.codigo
            proposta.delete()
            return JsonResponse({
                'success': True,
                'message': f'Proposta {codigo} excluída com sucesso!'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


