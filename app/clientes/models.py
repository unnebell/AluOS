from django.db import models

class Cliente(models.Model):
    nome = models.CharField(max_length=255)
    apelido = models.CharField(max_length=255, blank=True, null=True)
    rg = models.CharField(max_length=50, blank=True, null=True)
    cpf = models.CharField(max_length=50, blank=True, null=True)
    
    # Endereço
    cep = models.CharField(max_length=20, blank=True, null=True)
    cidade = models.CharField(max_length=100, blank=True, null=True)
    bairro = models.CharField(max_length=100, blank=True, null=True)
    endereco = models.CharField(max_length=255, blank=True, null=True)
    numero = models.CharField(max_length=20, blank=True, null=True)
    referencia = models.CharField(max_length=255, blank=True, null=True)
    
    # Contatos
    email = models.EmailField(blank=True, null=True)
    celular = models.CharField(max_length=50, blank=True, null=True)
    celular_secundario = models.CharField(max_length=50, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nome


class Proposta(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='propostas')
    codigo = models.CharField(max_length=50)
    status = models.CharField(max_length=50, choices=[('Fechada', 'Fechada'), ('Em análise', 'Em análise'), ('Não fechada', 'Não fechada')])
    valor_total = models.DecimalField(max_digits=10, decimal_places=2)
    forma_pagamento = models.CharField(max_length=100, blank=True, null=True)
    parcelas_pagas = models.IntegerField(default=0)
    total_parcelas = models.IntegerField(default=1)
    
    # Novos campos para detalhes
    pdf_proposta = models.FileField(upload_to='propostas/', blank=True, null=True)
    data_aceite = models.DateField(blank=True, null=True)
    prazo_material = models.DateField(blank=True, null=True)
    prazo_instalacao = models.DateField(blank=True, null=True)
    data_final = models.DateField(blank=True, null=True)
    data_primeiro_pagamento = models.DateField(blank=True, null=True)
    desconto = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    valor_entrada = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    pagamento_avulso = models.BooleanField(default=False)
    pagamento_atrasado = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.codigo


class ItemProposta(models.Model):
    proposta = models.ForeignKey(Proposta, on_delete=models.CASCADE, related_name='itens')
    nome = models.CharField(max_length=255)
    status = models.CharField(max_length=50, choices=[('Executado', 'Executado'), ('Pendente', 'Pendente')])

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nome


class Parcela(models.Model):
    proposta = models.ForeignKey(Proposta, on_delete=models.CASCADE, related_name='parcelas')
    numero = models.IntegerField()
    titulo = models.CharField(max_length=100, blank=True, null=True)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data_vencimento = models.DateField()
    paga = models.BooleanField(default=False)
    data_pagamento = models.DateField(blank=True, null=True)
    comprovante = models.FileField(upload_to='comprovantes/', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['numero']

    def __str__(self):
        return f"Proposta {self.proposta.codigo} - Parcela {self.numero}"

