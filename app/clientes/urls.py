from django.urls import path
from . import views

urlpatterns = [
    path('', views.clientes, name='clientes'),
    path('novo/', views.cliente_novo, name='cliente_novo'),
    path('validar/', views.validar_campo, name='cliente_validar'),
    path('<int:cliente_id>/', views.cliente_detalhe, name='cliente_detalhe'),
    path('<int:cliente_id>/excluir/', views.cliente_excluir, name='cliente_excluir'),
    path('<int:cliente_id>/propostas/', views.cliente_propostas, name='cliente_propostas'),
]
