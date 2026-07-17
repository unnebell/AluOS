from django.urls import path
from . import views

urlpatterns = [
    path('', views.clientes, name='clientes'),
    path('novo/', views.cliente_novo, name='cliente_novo'),
    path('validar/', views.validar_campo, name='cliente_validar'),
    path('<int:cliente_id>/', views.cliente_detalhe, name='cliente_detalhe'),
    path('<int:cliente_id>/propostas/', views.cliente_propostas, name='cliente_propostas'),
    path('<int:cliente_id>/propostas/nova/', views.criar_proposta, name='criar_proposta'),
    path('propostas/<int:proposta_id>/editar/', views.editar_proposta, name='editar_proposta'),
    path('propostas/<int:proposta_id>/excluir/', views.excluir_proposta, name='excluir_proposta'),
    path('propostas/<int:proposta_id>/pagamento-avulso/', views.adicionar_pagamento_avulso, name='adicionar_pagamento_avulso'),
    path('parcelas/<int:parcela_id>/pagar/', views.pagar_parcela, name='pagar_parcela'),
    path('parcelas/<int:parcela_id>/estornar/', views.estornar_parcela, name='estornar_parcela'),
    path('parcelas/<int:parcela_id>/editar/', views.editar_parcela, name='editar_parcela'),
    path('<int:cliente_id>/excluir/', views.cliente_excluir, name='cliente_excluir'),
]


