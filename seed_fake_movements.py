import os
import sys
import django
from datetime import datetime, timedelta

# Configura o ambiente do Django
sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from app.produtos.models import Produto, Movimentacao
from django.utils import timezone
from django.contrib.auth.models import User

def main():
    print("Iniciando criação de dados fake para movimentações...")
    
    # Obter ou criar um usuário administrador para lançar as movimentações
    usuario = User.objects.filter(is_superuser=True).first()
    if not usuario:
        usuario = User.objects.first()
        
    produtos = Produto.objects.filter(ativo=True)[:10] # pegar os primeiros 10 produtos ativos
    if not produtos.exists():
        print("Erro: Nenhum produto ativo encontrado no banco de dados!")
        return

    # Definir datas relativas ao dia de hoje (31/07/2026)
    hoje = timezone.localtime(timezone.now()).date()
    
    # 1. Movimentações para ontem (Diário) - 30/07/2026
    ontem = hoje - timedelta(days=1)
    # 2. Movimentações para a semana anterior (Semanal) - Segunda a Sexta da semana anterior (20/07/2026 a 24/07/2026)
    dias_ate_segunda_anterior = hoje.weekday() + 7
    segunda_anterior = hoje - timedelta(days=dias_ate_segunda_anterior)
    
    # 3. Movimentações para o mês anterior (Mensal) - Ex: Junho/2026 (01/06/2026 a 30/06/2026)
    primeiro_dia_mes_atual = hoje.replace(day=1)
    ultimo_dia_mes_anterior = primeiro_dia_mes_atual - timedelta(days=1)
    inicio_mes_anterior = ultimo_dia_mes_anterior.replace(day=1)

    print(f"Data de hoje considerada: {hoje}")
    print(f"Fake Diário (Ontem): {ontem}")
    print(f"Fake Semanal (Seg-Sex Anterior): {segunda_anterior} a {segunda_anterior + timedelta(days=4)}")
    print(f"Fake Mensal (Mês Anterior): {inicio_mes_anterior} a {ultimo_dia_mes_anterior}")

    # Limpar qualquer movimentação antiga para evitar duplicados indesejados nas datas específicas
    Movimentacao.objects.all().delete()
    print("Movimentações antigas removidas.")

    # Criar novos registros de movimentações
    for i, prod in enumerate(produtos):
        # Garantir que o produto tenha estoque suficiente para as saídas simuladas
        prod.quantidade = 500
        prod.save()

        # --- DIÁRIO (Ontem) ---
        # Produto i recebe uma entrada e uma saída ontem
        if i % 2 == 0:
            m1 = Movimentacao(produto=prod, tipo='entrada', quantidade=10, criado_por=usuario)
            m1.save()
            Movimentacao.objects.filter(pk=m1.pk).update(created_at=timezone.make_aware(datetime.combine(ontem, datetime.min.time()) + timedelta(hours=9)))
            
            m2 = Movimentacao(produto=prod, tipo='saida', quantidade=4, criado_por=usuario, data_saida=ontem)
            m2.save()
            Movimentacao.objects.filter(pk=m2.pk).update(created_at=timezone.make_aware(datetime.combine(ontem, datetime.min.time()) + timedelta(hours=14)))
        else:
            m1 = Movimentacao(produto=prod, tipo='saida', quantidade=3, criado_por=usuario, data_saida=ontem)
            m1.save()
            Movimentacao.objects.filter(pk=m1.pk).update(created_at=timezone.make_aware(datetime.combine(ontem, datetime.min.time()) + timedelta(hours=10)))

        # --- SEMANAL (Semana anterior) ---
        # Produtos recebem movimentações espalhadas entre segunda e sexta da semana anterior
        for dia_offset in range(5): # 0 = Segunda, 4 = Sexta
            dia_mov = segunda_anterior + timedelta(days=dia_offset)
            if (i + dia_offset) % 3 == 0:
                m = Movimentacao(produto=prod, tipo='entrada', quantidade=15, criado_por=usuario)
                m.save()
                Movimentacao.objects.filter(pk=m.pk).update(created_at=timezone.make_aware(datetime.combine(dia_mov, datetime.min.time()) + timedelta(hours=11)))
            if (i + dia_offset) % 2 == 0:
                m = Movimentacao(produto=prod, tipo='saida', quantidade=5, criado_por=usuario, data_saida=dia_mov)
                m.save()
                Movimentacao.objects.filter(pk=m.pk).update(created_at=timezone.make_aware(datetime.combine(dia_mov, datetime.min.time()) + timedelta(hours=16)))

        # --- MENSAL (Mês anterior - focado em saídas/vendas) ---
        # Produtos recebem saídas no mês anterior
        for dia_offset in range(1, 28, 5): # Criando movimentações ao longo do mês anterior
            dia_mov = inicio_mes_anterior + timedelta(days=dia_offset)
            m_saida = Movimentacao(produto=prod, tipo='saida', quantidade=8, criado_por=usuario, data_saida=dia_mov)
            m_saida.save()
            Movimentacao.objects.filter(pk=m_saida.pk).update(created_at=timezone.make_aware(datetime.combine(dia_mov, datetime.min.time()) + timedelta(hours=15)))
            
            # Entrada ocasional para balanceamento
            if i % 3 == 0:
                m_entrada = Movimentacao(produto=prod, tipo='entrada', quantidade=20, criado_por=usuario)
                m_entrada.save()
                Movimentacao.objects.filter(pk=m_entrada.pk).update(created_at=timezone.make_aware(datetime.combine(dia_mov, datetime.min.time()) + timedelta(hours=10)))

    print("Criação de dados fake concluída com sucesso!")

if __name__ == '__main__':
    main()
