from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models.signals import pre_save
from django.dispatch import receiver

class Produto(models.Model):
    id_fabricante = models.CharField(max_length=100, blank=True, null=True, db_index=True, verbose_name="Cód. Fornecedor")
    localizacao = models.CharField(max_length=100, blank=True, null=True, verbose_name="Localização")
    fabricante = models.CharField(max_length=100, db_index=True, verbose_name="Fornecedor")
    linha = models.CharField(max_length=100, blank=True, null=True, verbose_name="Linha do Fornecedor")
    descricao = models.CharField(max_length=255, verbose_name="Descrição")
    acabamento = models.CharField(max_length=100, verbose_name="Acabamento")
    tamanho = models.CharField(max_length=100, blank=True, null=True, verbose_name="Tamanho")
    unidade = models.CharField(max_length=20, verbose_name="Unidade")
    quantidade = models.IntegerField(default=0, verbose_name="Quantidade")
    preco_custo = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Preço de Custo")
    preco_venda = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Preço de Venda")
    formula_venda = models.CharField(max_length=255, default="custo * 2 * 1.25", verbose_name="Fórmula de Venda")
    grupo = models.CharField(max_length=100, blank=True, null=True, db_index=True, verbose_name="Grupo")
    sub_grupo = models.CharField(max_length=100, blank=True, null=True, verbose_name="Sub-grupo")
    ativo = models.BooleanField(default=True, db_index=True, verbose_name="Ativo")

    criado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='produtos_criados', verbose_name="Criado por")
    atualizado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='produtos_atualizados', verbose_name="Atualizado por")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']
        verbose_name = "Produto"
        verbose_name_plural = "Produtos"
        permissions = [
            ("pode_criar_produto", "Pode criar produtos"),
            ("pode_editar_produto", "Pode editar produtos"),
            ("pode_excluir_produto", "Pode excluir produtos"),
        ]

    def clean(self):
        super().clean()
        if self.quantidade is not None and self.quantidade < 0:
            raise ValidationError({'quantidade': 'A quantidade em estoque não pode ser negativa.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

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

    def clean(self):
        super().clean()
        if self.quantidade is not None and self.quantidade < 0:
            raise ValidationError({'quantidade': 'A quantidade do pedido de compra não pode ser negativa.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Pedido {self.id} - {self.produto.descricao}"


class HistoricoProduto(models.Model):
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name='historicos', verbose_name="Produto")
    campo = models.CharField(max_length=100, verbose_name="Campo")
    valor_antigo = models.TextField(blank=True, null=True, verbose_name="Valor Antigo")
    valor_novo = models.TextField(blank=True, null=True, verbose_name="Valor Novo")
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Usuário")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Data/Hora")

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Histórico do Produto"
        verbose_name_plural = "Históricos do Produto"

    def __str__(self):
        return f"Alteração no produto {self.produto_id} - Campo: {self.campo}"


@receiver(pre_save, sender=Produto)
def registrar_historico(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = Produto.objects.get(pk=instance.pk)
        except Produto.DoesNotExist:
            return

        campos = [
            'id_fabricante', 'localizacao', 'fabricante', 'linha', 'descricao',
            'acabamento', 'tamanho', 'unidade', 'quantidade', 'preco_custo',
            'preco_venda', 'formula_venda', 'grupo', 'sub_grupo', 'ativo'
        ]

        historicos_para_criar = []
        for campo in campos:
            old_val = getattr(old_instance, campo)
            new_val = getattr(instance, campo)

            if str(old_val) != str(new_val):
                historicos_para_criar.append(HistoricoProduto(
                    produto=instance,
                    campo=campo,
                    valor_antigo=str(old_val) if old_val is not None else '',
                    valor_novo=str(new_val) if new_val is not None else '',
                    usuario=instance.atualizado_por
                ))
        if historicos_para_criar:
            HistoricoProduto.objects.bulk_create(historicos_para_criar)


class Movimentacao(models.Model):
    TIPO_CHOICES = [
        ('entrada', 'Entrada'),
        ('saida', 'Saída'),
    ]
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name='movimentacoes', verbose_name="Produto")
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, verbose_name="Tipo")
    quantidade = models.IntegerField(verbose_name="Quantidade")
    criado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Lançado por")
    created_at = models.DateTimeField(auto_now_add=True)

    # Campos específicos de Entrada (Nota de Entrada)
    numero_nf = models.CharField(max_length=100, blank=True, null=True, verbose_name="Nº NF")
    fornecedor = models.CharField(max_length=255, blank=True, null=True, verbose_name="Fornecedor")
    data_nf = models.DateField(blank=True, null=True, verbose_name="Data NF")
    data_contabil = models.DateField(blank=True, null=True, verbose_name="Dt. Contábil")
    data_lancamento = models.DateField(blank=True, null=True, verbose_name="Data Lanç.")
    valor = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, verbose_name="Valor R$")
    numero_interno = models.CharField(max_length=100, blank=True, null=True, verbose_name="N. Interno")

    # Campos específicos de Saída
    data_saida = models.DateField(blank=True, null=True, verbose_name="Data Saída")
    destino = models.CharField(max_length=255, blank=True, null=True, verbose_name="Destino")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Movimentação"
        verbose_name_plural = "Movimentações"

    def clean(self):
        super().clean()
        if self.quantidade is not None and self.quantidade <= 0:
            raise ValidationError({'quantidade': 'A quantidade deve ser maior que zero.'})
        if self.tipo == 'saida' and self.produto and self.produto.quantidade < self.quantidade:
            raise ValidationError({'quantidade': 'Quantidade insuficiente em estoque.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        is_new = self.pk is None
        if is_new:
            if self.tipo == 'entrada':
                self.produto.quantidade += self.quantidade
            elif self.tipo == 'saida':
                self.produto.quantidade -= self.quantidade
            self.produto.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.quantidade} un - {self.produto.descricao}"

