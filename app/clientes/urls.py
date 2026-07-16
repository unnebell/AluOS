from django.urls import path
from . import views

urlpatterns = [
    path('', views.clientes, name='clientes'),
    path('novo/', views.cliente_novo, name='cliente_novo'),
    path('validar/', views.validar_campo, name='cliente_validar'),
    path('<int:cliente_id>/', views.cliente_detalhe, name='cliente_detalhe'),
    path('<int:cliente_id>/excluir/', views.cliente_excluir, name='cliente_excluir'),
    path('<int:cliente_id>/propostas/', views.cliente_propostas, name='cliente_propostas'),
    path('propostas/<int:proposta_id>/editar/', views.editar_proposta, name='editar_proposta'),
    path('parcelas/<int:parcela_id>/pagar/', views.pagar_parcela, name='pagar_parcela'),
    path('parcelas/<int:parcela_id>/estornar/', views.estornar_parcela, name='estornar_parcela'),
]
