from django.db import models

class Produto(models.Model):
    id_fabricante = models.CharField(max_length=100, blank=True, null=True, verbose_name="ID Fabricante")
    localizacao = models.CharField(max_length=100, blank=True, null=True, verbose_name="Localização")
    fabricante = models.CharField(max_length=100, verbose_name="Fabricante")
    linha = models.CharField(max_length=100, blank=True, null=True, verbose_name="Linha do Fabricante")
    descricao = models.CharField(max_length=255, verbose_name="Descrição")
    acabamento = models.CharField(max_length=100, verbose_name="Acabamento")
    tamanho = models.CharField(max_length=100, blank=True, null=True, verbose_name="Tamanho")
    unidade = models.CharField(max_length=20, verbose_name="Unidade")
    quantidade = models.IntegerField(default=0, verbose_name="Quantidade")
    preco_custo = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Preço de Custo")
    preco_venda = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Preço de Venda")
    formula_venda = models.CharField(max_length=255, default="custo * 2 * 1.25", verbose_name="Fórmula de Venda")
    grupo = models.CharField(max_length=100, blank=True, null=True, verbose_name="Grupo")
    sub_grupo = models.CharField(max_length=100, blank=True, null=True, verbose_name="Sub-grupo")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']
        verbose_name = "Produto"
        verbose_name_plural = "Produtos"

    def __str__(self):
        return f"{self.id} - {self.descricao}"


class PedidoCompra(models.Model):
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name='pedidos', verbose_name="Produto")
    data_pedido = models.DateField(verbose_name="Data do Pedido")
    quantidade = models.IntegerField(verbose_name="Quantidade")
    nota = models.CharField(max_length=255, blank=True, null=True, verbose_name="Nota do Pedido")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-data_pedido']
        verbose_name = "Pedido de Compra"
        verbose_name_plural = "Pedidos de Compra"

    def __str__(self):
        return f"Pedido {self.id} - {self.produto.descricao}"
