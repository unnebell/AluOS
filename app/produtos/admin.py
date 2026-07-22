from django.contrib import admin
from .models import Produto, PedidoCompra, HistoricoProduto, Movimentacao

@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ('id', 'descricao', 'fabricante', 'quantidade', 'preco_venda', 'ativo', 'criado_por', 'atualizado_por')
    list_filter = ('ativo', 'fabricante', 'grupo')
    search_fields = ('descricao', 'fabricante', 'id_fabricante')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(PedidoCompra)
class PedidoCompraAdmin(admin.ModelAdmin):
    list_display = ('id', 'produto', 'data_pedido', 'quantidade', 'nota')
    list_filter = ('data_pedido',)
    search_fields = ('produto__descricao', 'nota')

@admin.register(HistoricoProduto)
class HistoricoProdutoAdmin(admin.ModelAdmin):
    list_display = ('id', 'produto', 'campo', 'valor_antigo', 'valor_novo', 'usuario', 'timestamp')
    list_filter = ('campo', 'timestamp', 'usuario')
    search_fields = ('produto__descricao', 'campo')
    readonly_fields = ('timestamp',)

@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = ('id', 'produto', 'tipo', 'quantidade', 'numero_nf', 'fornecedor', 'destino', 'criado_por', 'created_at')
    list_filter = ('tipo', 'created_at')
    search_fields = ('produto__descricao', 'numero_nf', 'fornecedor', 'destino')

