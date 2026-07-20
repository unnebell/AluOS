import uuid
import os
from django.db import models
from django.utils.text import slugify
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

def validar_tamanho_arquivo(value):
    limite_megabytes = 10
    if value.size > limite_megabytes * 1024 * 1024:
        raise ValidationError(f"O tamanho máximo permitido para arquivos é de {limite_megabytes}MB.")

def obter_caminho_proposta(instance, filename):
    cliente_id = instance.cliente.id
    cliente_dir = f"cliente_{cliente_id}" if cliente_id else "cliente_temp"
    codigo_slug = slugify(instance.codigo)
    _, ext = os.path.splitext(filename)
    novo_nome = f"{uuid.uuid4()}{ext.lower()}"
    return f"{cliente_dir}/propostas/{codigo_slug}/{novo_nome}"

def obter_caminho_comprovante(instance, filename):
    proposta = instance.proposta
    cliente_id = proposta.cliente.id
    cliente_dir = f"cliente_{cliente_id}" if cliente_id else "cliente_temp"
    codigo_slug = slugify(proposta.codigo)
    _, ext = os.path.splitext(filename)
    novo_nome = f"{uuid.uuid4()}{ext.lower()}"
    return f"{cliente_dir}/propostas/{codigo_slug}/comprovantes/{novo_nome}"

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
    pdf_proposta = models.FileField(
        upload_to=obter_caminho_proposta, 
        validators=[FileExtensionValidator(allowed_extensions=['pdf']), validar_tamanho_arquivo],
        blank=True, 
        null=True
    )
    pdf_nome_original = models.CharField(max_length=255, blank=True, null=True)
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

    def save(self, *args, **kwargs):
        if self.id:
            try:
                antigo = Proposta.objects.get(id=self.id)
                if antigo.pdf_proposta and antigo.pdf_proposta != self.pdf_proposta:
                    antigo.pdf_proposta.delete(save=False)
            except Proposta.DoesNotExist:
                pass
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        import shutil
        import os
        from django.conf import settings
        from django.utils.text import slugify

        # Apaga o PDF da proposta do disco
        if self.pdf_proposta:
            self.pdf_proposta.delete(save=False)

        # Apaga comprovantes físicos de todas as parcelas
        for parc in self.parcelas.all():
            if parc.comprovante:
                parc.comprovante.delete(save=False)

        # Determina o caminho da pasta física da proposta
        cliente_id = self.cliente.id
        cliente_dir = f"cliente_{cliente_id}" if cliente_id else "cliente_temp"
        codigo_slug = slugify(self.codigo)
        pasta_proposta = os.path.join(settings.MEDIA_ROOT, cliente_dir, 'propostas', codigo_slug)

        super().delete(*args, **kwargs)

        # Remove a pasta física vazia ou residual após a exclusão do banco
        if os.path.exists(pasta_proposta):
            try:
                shutil.rmtree(pasta_proposta)
            except Exception as e:
                print(f"Erro ao remover pasta da proposta: {e}")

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
    comprovante = models.FileField(
        upload_to=obter_caminho_comprovante, 
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png']), validar_tamanho_arquivo],
        blank=True, 
        null=True
    )
    comprovante_nome_original = models.CharField(max_length=255, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['numero']

    def save(self, *args, **kwargs):
        if self.id:
            try:
                antiga = Parcela.objects.get(id=self.id)
                if antiga.comprovante and antiga.comprovante != self.comprovante:
                    antiga.comprovante.delete(save=False)
            except Parcela.DoesNotExist:
                pass
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.comprovante:
            self.comprovante.delete(save=False)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"Proposta {self.proposta.codigo} - Parcela {self.numero}"

