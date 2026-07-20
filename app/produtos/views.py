from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Sum
from django.http import JsonResponse
from .models import Produto, PedidoCompra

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
            Q(sub_grupo__icontains=query)
        ).order_by('id')
    else:
        lista_produtos = Produto.objects.all().order_by('id')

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
    itens = Produto.objects.filter(quantidade__lt=50).order_by('quantidade')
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
def produto_detalhe(request, pk):
    produto = get_object_or_404(Produto, pk=pk)
    data = {
        'id': produto.id,
        'id_fabricante': produto.id_fabricante or '',
        'localizacao': produto.localizacao or '',
        'fabricante': produto.fabricante,
        'linha': produto.linha or '',
        'descricao': produto.descricao,
        'acabamento': produto.acabamento,
        'tamanho': produto.tamanho or '',
        'unidade': produto.unidade,
        'quantidade': produto.quantidade,
        'preco_custo': float(produto.preco_custo),
        'preco_venda': float(produto.preco_venda),
        'formula_venda': produto.formula_venda,
        'grupo': produto.grupo or '',
        'sub_grupo': produto.sub_grupo or '',
    }
    return JsonResponse(data)

@login_required(login_url='auth')
def produto_salvar(request, pk=None):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)

    fabricante = request.POST.get('fabricante', '').strip()
    descricao = request.POST.get('descricao', '').strip()
    acabamento = request.POST.get('acabamento', '').strip()
    unidade = request.POST.get('unidade', '').strip()
    quantidade_str = request.POST.get('quantidade', '0').strip()
    preco_custo_str = request.POST.get('preco_custo', '0').strip()
    preco_venda_str = request.POST.get('preco_venda', '0').strip()

    # Validações obrigatórias
    erros = []
    if not fabricante:
        erros.append('O fabricante é obrigatório.')
    if not descricao:
        erros.append('A descrição é obrigatória.')
    if not acabamento:
        erros.append('O acabamento é obrigatório.')
    if not unidade:
        erros.append('A unidade é obrigatória.')

    quantidade = clean_int(quantidade_str)
    preco_custo = clean_float(preco_custo_str)
    preco_venda = clean_float(preco_venda_str)

    if erros:
        return JsonResponse({'success': False, 'errors': erros})

    if pk:
        produto = get_object_or_404(Produto, pk=pk)
    else:
        produto = Produto()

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

    try:
        produto.save()
        return JsonResponse({'success': True, 'message': 'Produto salvo com sucesso!'})
    except Exception as e:
        return JsonResponse({'success': False, 'errors': [f'Erro ao salvar: {str(e)}']})

@login_required(login_url='auth')
def produto_excluir(request, pk):
    if request.method == 'POST':
        produto = get_object_or_404(Produto, pk=pk)
        try:
            produto.delete()
            return JsonResponse({'success': True, 'message': 'Produto excluído com sucesso!'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao excluir: {str(e)}'})
    return JsonResponse({'success': False, 'message': 'Método não permitido.'}, status=405)
