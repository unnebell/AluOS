from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.http import JsonResponse
from .models import Cliente, Proposta, ItemProposta, Parcela

def clean_float(val):
    if not val:
        return 0.0
    val_str = str(val).replace('R$', '').replace('.', '').replace(',', '.').replace('\xa0', '').strip()
    if not val_str:
        return 0.0
    try:
        return float(val_str)
    except ValueError:
        return 0.0
def validar_cpf_cnpj(documento):
    if not documento:
        return True  # Não preenchido é permitido se não for obrigatório
    doc_clean = ''.join(filter(str.isdigit, documento))
    if len(doc_clean) == 11:
        # Validar CPF
        if doc_clean == doc_clean[0] * 11:
            return False
        for i in range(9, 11):
            soma = sum(int(doc_clean[num]) * ((i + 1) - num) for num in range(i))
            d = ((soma * 10) % 11) % 10
            if d != int(doc_clean[i]):
                return False
        return True
    elif len(doc_clean) == 14:
        # Validar CNPJ
        if doc_clean == doc_clean[0] * 14:
            return False
        # Primeiro dígito
        tamanho = 12
        numeros = doc_clean[:tamanho]
        soma = 0
        pos = 5
        for num in numeros:
            soma += int(num) * pos
            pos -= 1
            if pos < 2:
                pos = 9
        resultado = 0 if (soma % 11) < 2 else 11 - (soma % 11)
        if resultado != int(doc_clean[12]):
            return False
        # Segundo dígito
        tamanho = 13
        numeros = doc_clean[:tamanho]
        soma = 0
        pos = 6
        for num in numeros:
            soma += int(num) * pos
            pos -= 1
            if pos < 2:
                pos = 9
        resultado = 0 if (soma % 11) < 2 else 11 - (soma % 11)
        if resultado != int(doc_clean[13]):
            return False
        return True
    return False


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

    # Métricas dinâmicas para esquadrias/box
    from django.db.models import Sum
    
    orcamentos_analise = Proposta.objects.filter(status='Em análise').count()
    obras_fechadas = Proposta.objects.filter(status='Fechada').count()
    
    total_faturado_query = Proposta.objects.filter(status='Fechada').aggregate(total=Sum('valor_total'))
    total_faturado = total_faturado_query['total'] or 0
    total_faturado_str = f"R$ {total_faturado:,.2f}".replace(',', 'v').replace('.', ',').replace('v', '.')

    context = {
        'clientes': lista_clientes,
        'query': query,
        'total_registros': lista_clientes.count(),
        'total_clientes_base': Cliente.objects.count(),
        'orcamentos_analise': orcamentos_analise,
        'obras_fechadas': obras_fechadas,
        'total_faturado': total_faturado_str
    }
    return render(request, 'clientes/clientes.html', context)


@login_required(login_url='auth')
def cliente_novo(request):
    if not request.user.has_perm('clientes.add_cliente'):
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.method == 'POST':
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para cadastrar clientes.'}, status=403)
        from django.contrib import messages
        messages.error(request, 'Você não tem permissão para cadastrar clientes.')
        return redirect('clientes')

    if request.method == 'POST':
        nome = request.POST.get('nome', '').strip()
        cpf = request.POST.get('cpf', '').strip()
        rg = request.POST.get('rg', '').strip()
        email = request.POST.get('email', '').strip()
        celular = request.POST.get('celular', '').strip()
        celular_secundario = request.POST.get('celular_secundario', '').strip()

        # Limpa formatação para contar dígitos e validar
        cpf_clean = ''.join(filter(str.isdigit, cpf))
        
        # Se for CNPJ (mais de 11 dígitos), limpa o RG automaticamente
        if len(cpf_clean) > 11:
            rg = ''

        # Validações de campos obrigatórios
        if not nome:
            return JsonResponse({'success': False, 'message': 'O campo Nome é obrigatório.'})
        

        # Validação Matemática de CPF/CNPJ
        if cpf and not validar_cpf_cnpj(cpf):
            tipo = 'CNPJ' if len(cpf_clean) > 11 else 'CPF'
            return JsonResponse({'success': False, 'message': f'O {tipo} informado é inválido.'})

        # Validações de duplicidade (CPF e RG)
        if cpf and Cliente.objects.filter(cpf=cpf).exists():
            return JsonResponse({'success': False, 'message': 'Já existe um cliente cadastrado com este CPF/CNPJ.'})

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
    if not request.user.has_perm('clientes.view_cliente'):
        from django.contrib import messages
        messages.error(request, 'Você não tem permissão para visualizar os detalhes deste cliente.')
        return redirect('clientes')

    cliente = get_object_or_404(Cliente, id=cliente_id)

    if request.method == 'POST':
        if not request.user.has_perm('clientes.change_cliente'):
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para editar clientes.'}, status=403)

        nome = request.POST.get('nome', '').strip()
        cpf = request.POST.get('cpf', '').strip()
        rg = request.POST.get('rg', '').strip()
        email = request.POST.get('email', '').strip()
        celular = request.POST.get('celular', '').strip()
        celular_secundario = request.POST.get('celular_secundario', '').strip()

        # Limpa formatação para contar dígitos e validar
        cpf_clean = ''.join(filter(str.isdigit, cpf))
        
        # Se for CNPJ (mais de 11 dígitos), limpa o RG automaticamente
        if len(cpf_clean) > 11:
            rg = ''

        # Validações de campos obrigatórios
        if not nome:
            return JsonResponse({'success': False, 'message': 'O campo Nome é obrigatório.'})
        

        # Validação Matemática de CPF/CNPJ
        if cpf and not validar_cpf_cnpj(cpf):
            tipo = 'CNPJ' if len(cpf_clean) > 11 else 'CPF'
            return JsonResponse({'success': False, 'message': f'O {tipo} informado é inválido.'})

        # Validações de duplicidade (CPF e RG)
        if cpf and Cliente.objects.filter(cpf=cpf).exclude(id=cliente.id).exists():
            return JsonResponse({'success': False, 'message': 'Já existe outro cliente cadastrado com este CPF/CNPJ.'})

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


def calcular_dias_uteis_python(data_inicio, data_fim):
    import datetime
    if not data_inicio or not data_fim:
        return 0
    if isinstance(data_inicio, str):
        try:
            data_inicio = datetime.datetime.strptime(data_inicio, '%Y-%m-%d').date()
        except:
            return 0
    if isinstance(data_fim, str):
        try:
            data_fim = datetime.datetime.strptime(data_fim, '%Y-%m-%d').date()
        except:
            return 0
    
    if data_inicio >= data_fim:
        return 0
        
    def obter_feriados_ano(ano):
        feriados = set()
        # Feriados fixos nacionais e Belém/PA
        feriados.add((1, 1))   # Ano Novo
        feriados.add((12, 1))  # Aniversário Belém
        feriados.add((21, 4))  # Tiradentes
        feriados.add((1, 5))   # Dia do Trabalho
        feriados.add((9, 6))   # Adesão do Grão-Pará
        feriados.add((15, 8))  # Adesão do Pará / Assunção
        feriados.add((7, 9))   # Independência
        feriados.add((12, 10)) # Nossa Senhora Aparecida
        feriados.add((2, 11))  # Finados
        feriados.add((15, 11)) # Proclamação da República
        feriados.add((20, 11)) # Consciência Negra
        feriados.add((8, 12))  # Nossa Senhora da Conceição
        feriados.add((25, 12)) # Natal
        
        # Páscoa e móveis (Meeus/Jones/Butcher)
        a = ano % 19
        b = ano // 100
        c = ano % 100
        d = b // 4
        e = b % 4
        f = (b + 8) // 25
        g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30
        i = c // 4
        k = c % 4
        l = (32 + 2 * e + 2 * i - h - k) % 7
        m = (a + 11 * h + 22 * l) // 451
        mes = (h + l - 7 * m + 114) // 31
        dia = ((h + l - 7 * m + 114) % 31) + 1
        
        pascoa = datetime.date(ano, mes, dia)
        
        # Feriados móveis correspondentes
        sexta_santa = pascoa - datetime.timedelta(days=2)
        carnaval = pascoa - datetime.timedelta(days=47)
        segunda_carnaval = pascoa - datetime.timedelta(days=48)
        corpus_christi = pascoa + datetime.timedelta(days=60)
        
        feriados.add((sexta_santa.day, sexta_santa.month))
        feriados.add((carnaval.day, carnaval.month))
        feriados.add((segunda_carnaval.day, segunda_carnaval.month))
        feriados.add((corpus_christi.day, corpus_christi.month))
        
        return feriados

    dias_uteis = 0
    curr = data_inicio
    feriados_cache = {}
    
    while curr < data_fim:
        curr += datetime.timedelta(days=1)
        if curr.weekday() not in (5, 6): # segunda a sexta
            ano = curr.year
            if ano not in feriados_cache:
                feriados_cache[ano] = obter_feriados_ano(ano)
            if (curr.day, curr.month) not in feriados_cache[ano]:
                dias_uteis += 1
                
    return dias_uteis


@login_required(login_url='auth')
def cliente_propostas(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)
    propostas_existentes = Proposta.objects.filter(cliente=cliente)

    # Cálculo dos KPIs
    total_propostas = propostas_existentes.count()
    fechadas = propostas_existentes.filter(status='Fechada').count()
    em_aberto = propostas_existentes.filter(status='Em análise').count()
    
    # Cálculo das pendências financeiras (quanto falta pagar nas fechadas)
    pendencias_financeiras = 0.00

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
            total_banco = p.parcelas.count()
            if total_banco != p.total_parcelas:
                # Só recria do zero se nenhuma parcela estiver paga no banco
                if p.parcelas.filter(paga=True).count() == 0:
                    p.parcelas.all().delete()
                    venc_base = p.data_primeiro_pagamento or datetime.date.today()
                    total_parcelas_banco = p.total_parcelas or 1
                    valor_parcela = p.valor_total / total_parcelas_banco
                    for i in range(1, total_parcelas_banco + 1):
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
                else:
                    # Sincroniza o campo total_parcelas com a quantidade real do banco
                    p.total_parcelas = total_banco
                    p.save(update_fields=['total_parcelas'])

        # Serializa parcelas para o modal
        parcelas_list = []
        for parc in p.parcelas.all():
            parcelas_list.append({
                'id': parc.id,
                'numero': parc.numero,
                'titulo': parc.titulo or f"Recebimento {parc.numero}",
                'valor': float(parc.valor),
                'data_vencimento': parc.data_vencimento.strftime('%Y-%m-%d') if parc.data_vencimento else '',
                'data_vencimento_br': parc.data_vencimento.strftime('%d/%m/%Y') if parc.data_vencimento else '',
                'paga': parc.paga,
                'data_pagamento': parc.data_pagamento.strftime('%Y-%m-%d') if parc.data_pagamento else '',
                'data_pagamento_br': parc.data_pagamento.strftime('%d/%m/%Y') if parc.data_pagamento else '',
                'comprovante_url': parc.comprovante.url if parc.comprovante else '',
                'comprovante_nome': parc.comprovante_nome_original or ''
            })
        json_parcelas = json.dumps(parcelas_list)

        # Calcula dados financeiros com base nas parcelas reais do banco de dados
        parcelas_reais = p.parcelas.all()
        total_parcelas_banco = parcelas_reais.count()
        parcelas_pagas_banco = parcelas_reais.filter(paga=True).count()
        
        import django.db.models as db_models
        valor_pago = float(parcelas_reais.filter(paga=True).aggregate(total=db_models.Sum('valor'))['total'] or 0.0)
        valor_total_banco = float(p.valor_total or 0.0)
        desconto_banco = float(p.desconto or 0.0)
        valor_liquido = max(0.0, valor_total_banco - desconto_banco)
        valor_restante = max(0.0, valor_liquido - valor_pago)
        
        if p.status == 'Fechada':
            pendencias_financeiras += valor_restante
        
        if valor_liquido > 0:
            porcentagem_paga = int((valor_pago / valor_liquido) * 100)
        else:
            porcentagem_paga = 0
            
        parcelas_restantes = max(0, total_parcelas_banco - parcelas_pagas_banco)
        valor_parcela = valor_liquido / total_parcelas_banco if total_parcelas_banco > 0 else 0.0
            
        # Calcula dados e strings resumidas de prazos
        data_aceite_resumida = p.data_aceite.strftime('%d/%m') if p.data_aceite else '-'
        prazo_material_resumido = p.prazo_material.strftime('%d/%m') if p.prazo_material else '-'
        data_final_resumida = p.data_final.strftime('%d/%m') if p.data_final else '-'
        
        dias_material = calcular_dias_uteis_python(p.data_aceite, p.prazo_material) if p.data_aceite and p.prazo_material else 0
        dias_instalacao = calcular_dias_uteis_python(p.prazo_material, p.prazo_instalacao) if p.prazo_material and p.prazo_instalacao else 0

        # Serializa categorias
        categorias_list = [item.nome for item in p.itens.all()]
        json_categorias = json.dumps(categorias_list)

        propostas_detalhadas.append({
            'obj': p,
            'porcentagem_paga': porcentagem_paga,
            'valor_pago': valor_pago,
            'valor_restante': valor_restante,
            'parcelas_restantes': parcelas_restantes,
            'valor_parcela': valor_parcela,
            'itens': p.itens.all(),
            'json_parcelas': json_parcelas,
            'data_aceite_resumida': data_aceite_resumida,
            'prazo_material_resumido': prazo_material_resumido,
            'data_final_resumida': data_final_resumida,
            'dias_material': dias_material,
            'dias_instalacao': dias_instalacao,
            'json_categorias': json_categorias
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
def criar_proposta(request, cliente_id):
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
        cliente = get_object_or_404(Cliente, id=cliente_id)
        
        codigo = request.POST.get('codigo')
        status = request.POST.get('status')
        valor_total = request.POST.get('valor_total')
        desconto = request.POST.get('desconto') or '0'
        total_parcelas = request.POST.get('total_parcelas') or '1'
        parcelas_pagas = request.POST.get('parcelas_pagas') or '0'
        forma_pagamento = request.POST.get('forma_pagamento')
        
        # Prazos e Datas
        data_aceite = request.POST.get('data_aceite') or None
        prazo_material = request.POST.get('prazo_material') or None
        prazo_instalacao = request.POST.get('prazo_instalacao') or None
        data_final = request.POST.get('data_final') or None
        data_primeiro_pagamento = request.POST.get('data_primeiro_pagamento') or None
        
        valor_entrada = request.POST.get('valor_entrada') or '0'
        pagamento_avulso = request.POST.get('pagamento_avulso') == 'true'
        pagamento_atrasado = request.POST.get('pagamento_atrasado') == 'true'

        if not codigo:
            return JsonResponse({'success': False, 'message': 'O código da proposta é obrigatório.'})

        try:
            total_parcelas_val = int(total_parcelas) if total_parcelas else 1
        except ValueError:
            total_parcelas_val = 1
            
        try:
            parcelas_pagas_val = int(parcelas_pagas) if parcelas_pagas else 0
        except ValueError:
            parcelas_pagas_val = 0

        try:
            pdf_proposta_file = request.FILES.get('pdf_proposta')
            proposta = Proposta.objects.create(
                cliente=cliente,
                codigo=codigo,
                status=status,
                valor_total=clean_float(valor_total),
                desconto=clean_float(desconto),
                valor_entrada=clean_float(valor_entrada),
                pagamento_avulso=pagamento_avulso,
                total_parcelas=total_parcelas_val,
                parcelas_pagas=parcelas_pagas_val,
                forma_pagamento=forma_pagamento,
                data_aceite=data_aceite,
                prazo_material=prazo_material,
                prazo_instalacao=prazo_instalacao,
                data_final=data_final,
                data_primeiro_pagamento=data_primeiro_pagamento,
                pagamento_atrasado=pagamento_atrasado,
                pdf_proposta=pdf_proposta_file,
                pdf_nome_original=pdf_proposta_file.name if pdf_proposta_file else None
            )

            # Criar itens selecionados da proposta
            itens_selecionados = request.POST.getlist('itens')
            for item_nome in itens_selecionados:
                if item_nome:
                    ItemProposta.objects.create(proposta=proposta, nome=item_nome, status='Pendente')

            return JsonResponse({'success': True, 'message': 'Proposta criada com sucesso!', 'proposta_id': proposta.id})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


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
        valor_entrada = request.POST.get('valor_entrada')
        pagamento_avulso = request.POST.get('pagamento_avulso') == 'true'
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
                proposta.valor_total = clean_float(valor_total)
            if desconto is not None:
                proposta.desconto = clean_float(desconto)
            if valor_entrada is not None:
                proposta.valor_entrada = clean_float(valor_entrada)
            proposta.pagamento_avulso = pagamento_avulso
            if total_parcelas:
                try:
                    proposta.total_parcelas = int(total_parcelas)
                except ValueError:
                    proposta.total_parcelas = 1
            if parcelas_pagas:
                try:
                    proposta.parcelas_pagas = int(parcelas_pagas)
                except ValueError:
                    proposta.parcelas_pagas = 0
                    
            # Sincroniza campos estáticos com dados reais se houver parcelas salvas no banco
            if proposta.status == 'Fechada':
                total_banco = proposta.parcelas.count()
                if total_banco > 0:
                    proposta.total_parcelas = total_banco
                    proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            if forma_pagamento is not None:
                proposta.forma_pagamento = forma_pagamento
                
            proposta.data_aceite = data_aceite
            proposta.prazo_material = prazo_material
            proposta.prazo_instalacao = prazo_instalacao
            proposta.data_final = data_final
            proposta.data_primeiro_pagamento = data_primeiro_pagamento
            proposta.pagamento_atrasado = pagamento_atrasado
            
            pdf_proposta = request.FILES.get('pdf_proposta')
            if pdf_proposta:
                proposta.pdf_proposta = pdf_proposta
                proposta.pdf_nome_original = pdf_proposta.name
                
            proposta.save()

            # Atualiza itens/categorias da proposta
            itens_selecionados = request.POST.getlist('itens')
            proposta.itens.all().delete()
            for item_nome in itens_selecionados:
                if item_nome.strip():
                    ItemProposta.objects.create(proposta=proposta, nome=item_nome.strip()[:20], status='Pendente')

            return JsonResponse({'success': True, 'message': 'Proposta atualizada com sucesso!', 'proposta_id': proposta.id})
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
                parcela.comprovante_nome_original = comprovante.name
            parcela.save()

            # Recalcula a proposta pai
            proposta = parcela.proposta
            proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            proposta.save()

            return JsonResponse({
                'success': True,
                'message': f'Parcela {parcela.numero} paga com sucesso!',
                'parcelas_pagas': proposta.parcelas_pagas,
                'proposta_id': proposta.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
def estornar_parcela(request, parcela_id):
    if request.method == 'POST':
        parcela = get_object_or_404(Parcela, id=parcela_id)
        try:
            proposta = parcela.proposta
            parcela.delete()
            # Reordena os números das parcelas restantes para não haver saltos
            for idx, p in enumerate(proposta.parcelas.all().order_by('id'), 1):
                p.numero = idx
                p.save()

            # Recalcula a proposta pai
            proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            proposta.total_parcelas = proposta.parcelas.count()
            proposta.save()

            return JsonResponse({
                'success': True,
                'message': f'Estorno do pagamento realizado com sucesso!',
                'parcelas_pagas': proposta.parcelas_pagas,
                'proposta_id': proposta.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
def adicionar_pagamento_avulso(request, proposta_id):
    if request.method == 'POST':
        proposta = get_object_or_404(Proposta, id=proposta_id)
        titulo = request.POST.get('titulo')
        valor = request.POST.get('valor')
        data_pagamento = request.POST.get('data_pagamento')
        comprovante = request.FILES.get('comprovante')

        if not valor or not data_pagamento:
            return JsonResponse({'success': False, 'message': 'Valor e data de pagamento são obrigatórios.'})

        try:
            proximo_numero = proposta.parcelas.count() + 1
            if not titulo or not titulo.strip():
                titulo = f"Pagamento {proximo_numero}"

            parcela = Parcela.objects.create(
                proposta=proposta,
                numero=proximo_numero,
                titulo=titulo.strip(),
                valor=clean_float(valor),
                data_vencimento=data_pagamento,
                paga=True,
                data_pagamento=data_pagamento,
                comprovante=comprovante,
                comprovante_nome_original=comprovante.name if comprovante else None
            )

            # Recalcula
            proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            proposta.total_parcelas = proximo_numero
            proposta.save()

            return JsonResponse({
                'success': True,
                'message': 'Valor registrado com sucesso!',
                'proposta_id': proposta.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)

@login_required(login_url='auth')
def editar_parcela(request, parcela_id):
    if request.method == 'POST':
        parcela = get_object_or_404(Parcela, id=parcela_id)
        titulo = request.POST.get('titulo')
        valor = request.POST.get('valor')
        data_pagamento = request.POST.get('data_pagamento')
        comprovante = request.FILES.get('comprovante')
        remover_comprovante = request.POST.get('remover_comprovante') == 'true'

        if not valor or not data_pagamento:
            return JsonResponse({'success': False, 'message': 'Valor e data de pagamento são obrigatórios.'})

        try:
            if titulo and titulo.strip():
                parcela.titulo = titulo.strip()
            parcela.valor = clean_float(valor)
            parcela.data_vencimento = data_pagamento
            parcela.data_pagamento = data_pagamento
            
            if remover_comprovante:
                if parcela.comprovante:
                    parcela.comprovante.delete(save=False)
                parcela.comprovante = None
                parcela.comprovante_nome_original = None
            elif comprovante:
                parcela.comprovante = comprovante
                parcela.comprovante_nome_original = comprovante.name
                
            parcela.save()

            # Recalcula a proposta pai
            proposta = parcela.proposta
            proposta.parcelas_pagas = proposta.parcelas.filter(paga=True).count()
            proposta.save()

            return JsonResponse({
                'success': True,
                'message': 'Recebimento atualizado com sucesso!',
                'proposta_id': proposta.id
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


