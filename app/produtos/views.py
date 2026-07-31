from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.db import transaction
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Produto, PedidoCompra, Movimentacao

def clean_float(val):
    if not val:
        return 0.0
    val_str = str(val).replace('R$', '').replace('\xa0', '').strip()
    if not val_str:
        return 0.0
    # Se contiver vírgula, assume formato brasileiro (ex: 1.250,96) e limpa os pontos de milhar
    if ',' in val_str:
        val_str = val_str.replace('.', '').replace(',', '.')
    try:
        from decimal import Decimal
        return Decimal(val_str)
    except Exception:
        from decimal import Decimal
        return Decimal('0.00')

def clean_int(val):
    if not val:
        return 0
    val_str = str(val).strip()
    try:
        return int(val_str)
    except ValueError:
        return 0

@login_required(login_url='auth')
def produtos(request):
    query = request.GET.get('q', '').strip()
    selected_fabricante = request.GET.get('fabricante', '').strip()
    selected_grupo = request.GET.get('grupo', '').strip()
    selected_sub_grupo = request.GET.get('sub_grupo', '').strip()

    filters = Q(ativo=True)
    if query:
        search_filter = (
            Q(descricao__icontains=query) |
            Q(fabricante__icontains=query) |
            Q(id_fabricante__icontains=query) |
            Q(localizacao__icontains=query) |
            Q(grupo__icontains=query) |
            Q(sub_grupo__icontains=query) |
            Q(acabamento__icontains=query) |
            Q(tamanho__icontains=query)
        )
        if query.isdigit():
            search_filter |= Q(id=int(query)) | Q(quantidade=int(query))
        filters &= search_filter
    if selected_fabricante:
        filters &= Q(fabricante=selected_fabricante)
    if selected_grupo:
        filters &= Q(grupo=selected_grupo)
    if selected_sub_grupo:
        filters &= Q(sub_grupo=selected_sub_grupo)

    lista_produtos = Produto.objects.filter(filters).order_by('id')

    # Métricas para os KPIs
    total_produtos = lista_produtos.count()
    total_estoque = lista_produtos.aggregate(total=Sum('quantidade'))['total'] or 0
    
    # Itens com estoque baixo (quantidade < 50)
    estoque_baixo = lista_produtos.filter(quantidade__lt=50).count()

    # Itens Pedidos (pedidos de compra cadastrados)
    itens_pedidos = PedidoCompra.objects.count()

    # Listas de opções dinâmicas para os filtros em cascata
    fab_filter = Q(ativo=True)
    if selected_grupo:
        fab_filter &= Q(grupo=selected_grupo)
    if selected_sub_grupo:
        fab_filter &= Q(sub_grupo=selected_sub_grupo)
    fabricantes_list = Produto.objects.filter(fab_filter).values_list('fabricante', flat=True).distinct().order_by('fabricante')

    grp_filter = Q(ativo=True)
    if selected_fabricante:
        grp_filter &= Q(fabricante=selected_fabricante)
    if selected_sub_grupo:
        grp_filter &= Q(sub_grupo=selected_sub_grupo)
    grupos_list = Produto.objects.filter(grp_filter).exclude(grupo__isnull=True).exclude(grupo='').values_list('grupo', flat=True).distinct().order_by('grupo')

    sub_filter = Q(ativo=True)
    if selected_fabricante:
        sub_filter &= Q(fabricante=selected_fabricante)
    if selected_grupo:
        sub_filter &= Q(grupo=selected_grupo)
    sub_grupos_list = Produto.objects.filter(sub_filter).exclude(sub_grupo__isnull=True).exclude(sub_grupo='').values_list('sub_grupo', flat=True).distinct().order_by('sub_grupo')

    context = {
        'produtos': lista_produtos,
        'query': query,
        'selected_fabricante': selected_fabricante,
        'selected_grupo': selected_grupo,
        'selected_sub_grupo': selected_sub_grupo,
        'fabricantes_list': fabricantes_list,
        'grupos_list': grupos_list,
        'sub_grupos_list': sub_grupos_list,
        'total_produtos': total_produtos,
        'total_estoque': total_estoque,
        'estoque_baixo': estoque_baixo,
        'itens_pedidos': itens_pedidos,
    }
    return render(request, 'produtos/produtos.html', context)

@login_required(login_url='auth')
def produtos_estoque_baixo(request):
    itens = Produto.objects.filter(quantidade__lt=50, ativo=True).order_by('quantidade')
    data = [{
        'id': item.id,
        'descricao': item.descricao,
        'fabricante': item.fabricante,
        'quantidade': item.quantidade,
        'localizacao': item.localizacao or '-'
    } for item in itens]
    return JsonResponse({'success': True, 'data': data})

@login_required(login_url='auth')
def produtos_pedidos_compra(request):
    pedidos = PedidoCompra.objects.all().select_related('produto').order_by('-data_pedido')
    data = [{
        'id': ped.id,
        'produto_descricao': ped.produto.descricao,
        'data_pedido': ped.data_pedido.strftime('%d/%m/%Y'),
        'quantidade': ped.quantidade,
        'nota': ped.nota or '-'
    } for ped in pedidos]
    return JsonResponse({'success': True, 'data': data})

@login_required(login_url='auth')
def produto_criar(request):
    if not request.user.has_perm('produtos.pode_criar_produto'):
        from django.contrib import messages
        messages.error(request, 'Você não tem permissão para cadastrar novos produtos.')
        return redirect('produtos')

    if request.method == 'POST':
            
        fabricante = request.POST.get('fabricante', '').strip()
        descricao = request.POST.get('descricao', '').strip()
        acabamento = request.POST.get('acabamento', '').strip()
        unidade = request.POST.get('unidade', '').strip()
        quantidade_str = request.POST.get('quantidade', '0').strip()
        preco_custo_str = request.POST.get('preco_custo', '0').strip()
        preco_venda_str = request.POST.get('preco_venda', '0').strip()

        # Validações obrigatórias
        if not fabricante or not descricao or not acabamento or not unidade:
            return JsonResponse({'success': False, 'message': 'Preencha todos os campos obrigatórios (*)'})

        quantidade = clean_int(quantidade_str)
        preco_custo = clean_float(preco_custo_str)
        preco_venda = clean_float(preco_venda_str)

        produto = Produto(
            id_fabricante = request.POST.get('id_fabricante', '').strip() or None,
            localizacao = request.POST.get('localizacao', '').strip() or None,
            fabricante = fabricante,
            linha = request.POST.get('linha', '').strip() or None,
            descricao = descricao,
            acabamento = acabamento,
            tamanho = request.POST.get('tamanho', '').strip() or None,
            unidade = unidade,
            quantidade = quantidade,
            preco_custo = preco_custo,
            preco_venda = preco_venda,
            formula_venda = request.POST.get('formula_venda', 'custo * 2 * 1.25').strip(),
            grupo = request.POST.get('grupo', '').strip() or None,
            sub_grupo = request.POST.get('sub_grupo', '').strip() or None,
            criado_por = request.user,
            atualizado_por = request.user
        )

        try:
            with transaction.atomic():
                produto.save()
            return JsonResponse({
                'success': True,
                'message': 'Produto cadastrado com sucesso!',
                'redirect_url': '/produtos/'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao salvar: {str(e)}'})

    context = {
        'is_new': True,
        'produto': None,
        'historico': []
    }
    return render(request, 'produtos/produto_detalhe.html', context)


@login_required(login_url='auth')
def produto_detalhe(request, pk):
    if not request.user.has_perm('produtos.view_produto'):
        from django.contrib import messages
        messages.error(request, 'Você não tem permissão para visualizar os detalhes deste produto.')
        return redirect('produtos')

    produto = get_object_or_404(Produto, pk=pk)

    if request.method == 'POST':
        if not request.user.has_perm('produtos.pode_editar_produto'):
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para editar produtos.'}, status=403)
            
        fabricante = request.POST.get('fabricante', '').strip()
        descricao = request.POST.get('descricao', '').strip()
        acabamento = request.POST.get('acabamento', '').strip()
        unidade = request.POST.get('unidade', '').strip()
        preco_custo_str = request.POST.get('preco_custo', '0').strip()
        preco_venda_str = request.POST.get('preco_venda', '0').strip()

        if not fabricante or not descricao or not acabamento or not unidade:
            return JsonResponse({'success': False, 'message': 'Preencha todos os campos obrigatórios (*)'})

        preco_custo = clean_float(preco_custo_str)
        preco_venda = clean_float(preco_venda_str)

        produto.id_fabricante = request.POST.get('id_fabricante', '').strip() or None
        produto.localizacao = request.POST.get('localizacao', '').strip() or None
        produto.fabricante = fabricante
        produto.linha = request.POST.get('linha', '').strip() or None
        produto.descricao = descricao
        produto.acabamento = acabamento
        produto.tamanho = request.POST.get('tamanho', '').strip() or None
        produto.unidade = unidade
        produto.preco_custo = preco_custo
        produto.preco_venda = preco_venda
        produto.formula_venda = request.POST.get('formula_venda', 'custo * 2 * 1.25').strip()
        produto.grupo = request.POST.get('grupo', '').strip() or None
        produto.sub_grupo = request.POST.get('sub_grupo', '').strip() or None
        produto.atualizado_por = request.user

        try:
            with transaction.atomic():
                produto.save()
            return JsonResponse({
                'success': True,
                'message': 'Produto alterado com sucesso!'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao salvar: {str(e)}'})

    # GET
    from django.utils.timezone import localtime
    historico_lista = produto.historicos.all().select_related('usuario').order_by('-timestamp')
    historico_data = [{
        'campo': h.campo,
        'valor_antigo': h.valor_antigo,
        'valor_novo': h.valor_novo,
        'usuario': h.usuario.username if h.usuario else 'Sistema',
        'timestamp': localtime(h.timestamp).strftime('%d/%m/%Y %H:%M')
    } for h in historico_lista]

    movimentacoes_lista = produto.movimentacoes.all().select_related('criado_por').order_by('-created_at')
    movimentacoes_data = [{
        'tipo': m.tipo,
        'tipo_display': m.get_tipo_display(),
        'quantidade': m.quantidade,
        'usuario': m.criado_por.username if m.criado_por else 'Sistema',
        'created_at': localtime(m.created_at).strftime('%d/%m/%Y %H:%M'),
        # Entrada
        'numero_nf': m.numero_nf or '-',
        'fornecedor': m.fornecedor or '-',
        'data_nf': m.data_nf.strftime('%d/%m/%Y') if m.data_nf else '-',
        'data_contabil': m.data_contabil.strftime('%d/%m/%Y') if m.data_contabil else '-',
        'data_lancamento': m.data_lancamento.strftime('%d/%m/%Y') if m.data_lancamento else '-',
        'valor': f"R$ {m.valor:.2f}".replace('.', ',') if m.valor is not None else '-',
        'numero_interno': m.numero_interno or '-',
        # Saída
        'data_saida': m.data_saida.strftime('%d/%m/%Y') if m.data_saida else '-',
        'destino': m.destino or '-',
    } for m in movimentacoes_lista]

    context = {
        'is_new': False,
        'produto': produto,
        'historico': historico_data,
        'movimentacoes': movimentacoes_data
    }
    return render(request, 'produtos/produto_detalhe.html', context)


@login_required(login_url='auth')
def produto_movimentacao_criar(request, pk):
    if request.method == 'POST':
        if not request.user.has_perm('produtos.pode_editar_produto'):
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para registrar movimentações.'}, status=403)

        produto = get_object_or_404(Produto, pk=pk)
        tipo = request.POST.get('tipo', '').strip()
        quantidade_str = request.POST.get('quantidade', '0').strip()
        quantidade = clean_int(quantidade_str)

        if quantidade <= 0:
            return JsonResponse({'success': False, 'message': 'A quantidade deve ser maior que zero.'})

        mov = Movimentacao(
            produto=produto,
            tipo=tipo,
            quantidade=quantidade,
            criado_por=request.user
        )

        from django.utils.dateparse import parse_date
        
        if tipo == 'entrada':
            mov.numero_nf = request.POST.get('numero_nf', '').strip() or None
            mov.fornecedor = request.POST.get('fornecedor', '').strip() or None
            
            data_nf_str = request.POST.get('data_nf', '').strip()
            if data_nf_str:
                mov.data_nf = parse_date(data_nf_str)
                
            data_contabil_str = request.POST.get('data_contabil', '').strip()
            if data_contabil_str:
                mov.data_contabil = parse_date(data_contabil_str)
                
            data_lancamento_str = request.POST.get('data_lancamento', '').strip()
            if data_lancamento_str:
                mov.data_lancamento = parse_date(data_lancamento_str)
                
            valor_str = request.POST.get('valor', '').strip()
            if valor_str:
                mov.valor = clean_float(valor_str)
                
            mov.numero_interno = request.POST.get('numero_interno', '').strip() or None

        elif tipo == 'saida':
            data_saida_str = request.POST.get('data_saida', '').strip()
            if data_saida_str:
                mov.data_saida = parse_date(data_saida_str)
            else:
                from django.utils.timezone import localdate
                mov.data_saida = localdate()
            mov.destino = request.POST.get('destino', '').strip() or None

        try:
            with transaction.atomic():
                mov.save()
            return JsonResponse({'success': True, 'message': 'Movimentação lançada com sucesso!'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao salvar: {str(e)}'})

    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)


@login_required(login_url='auth')
@permission_required('produtos.pode_excluir_produto', raise_exception=True)
def produto_excluir(request, pk):
    if request.method == 'POST':
        produto = get_object_or_404(Produto, pk=pk)
        try:
            with transaction.atomic():
                produto.ativo = False
                produto.atualizado_por = request.user
                produto.save()
            return JsonResponse({'success': True, 'message': 'Produto excluído com sucesso!'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao excluir: {str(e)}'})
    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)
