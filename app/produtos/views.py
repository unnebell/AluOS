from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.db import transaction
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Produto, PedidoCompra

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
    if query:
        lista_produtos = Produto.objects.filter(
            Q(descricao__icontains=query) |
            Q(fabricante__icontains=query) |
            Q(id_fabricante__icontains=query) |
            Q(id__icontains=query) |
            Q(grupo__icontains=query) |
            Q(sub_grupo__icontains=query),
            ativo=True
        ).order_by('id')
    else:
        lista_produtos = Produto.objects.filter(ativo=True).order_by('id')

    # Métricas para os KPIs
    total_produtos = lista_produtos.count()
    total_estoque = lista_produtos.aggregate(total=Sum('quantidade'))['total'] or 0
    
    # 3. Itens com estoque baixo (quantidade < 50)
    estoque_baixo = lista_produtos.filter(quantidade__lt=50).count()

    # 4. Itens Pedidos (pedidos de compra cadastrados)
    itens_pedidos = PedidoCompra.objects.count()

    context = {
        'produtos': lista_produtos,
        'query': query,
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
    if request.method == 'POST':
        if not request.user.has_perm('produtos.pode_criar_produto'):
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para criar produtos.'}, status=403)
            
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
    produto = get_object_or_404(Produto, pk=pk)

    if request.method == 'POST':
        if not request.user.has_perm('produtos.pode_editar_produto'):
            return JsonResponse({'success': False, 'message': 'Você não tem permissão para editar produtos.'}, status=403)
            
        fabricante = request.POST.get('fabricante', '').strip()
        descricao = request.POST.get('descricao', '').strip()
        acabamento = request.POST.get('acabamento', '').strip()
        unidade = request.POST.get('unidade', '').strip()
        quantidade_str = request.POST.get('quantidade', '0').strip()
        preco_custo_str = request.POST.get('preco_custo', '0').strip()
        preco_venda_str = request.POST.get('preco_venda', '0').strip()

        if not fabricante or not descricao or not acabamento or not unidade:
            return JsonResponse({'success': False, 'message': 'Preencha todos os campos obrigatórios (*)'})

        quantidade = clean_int(quantidade_str)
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
        produto.quantidade = quantidade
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

    context = {
        'is_new': False,
        'produto': produto,
        'historico': historico_data
    }
    return render(request, 'produtos/produto_detalhe.html', context)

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
