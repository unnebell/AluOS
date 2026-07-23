from django.db import models
from django.contrib.auth.models import User

class RelatorioMovimentacao(models.Model):
    TIPO_CHOICES = [
        ('diario', 'Diário'),
        ('semanal', 'Semanal'),
        ('quinzenal', 'Quinzenal'),
        ('manual', 'Manual'),
    ]
    tipo_periodo = models.CharField(max_length=20, choices=TIPO_CHOICES, verbose_name="Período")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data de Execução")
    data_inicio = models.DateField(null=True, blank=True, verbose_name="Data Início")
    data_fim = models.DateField(null=True, blank=True, verbose_name="Data Fim")
    ajustado = models.BooleanField(default=False, verbose_name="Ajuste Realizado")
    dados_json = models.JSONField(verbose_name="Dados do Relatório")
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Executado por")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Relatório de Movimentação"
        verbose_name_plural = "Relatórios de Movimentação"

    def __str__(self):
        return f"Relatório {self.get_tipo_periodo_display()} - {self.created_at.strftime('%d/%m/%Y %H:%M')}"
