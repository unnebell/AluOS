from django.urls import path
from . import views

urlpatterns = [
    path('', views.movimentacao, name='movimentacao'),
    path('processar-xml/', views.processar_xml_nf, name='processar_xml_nf'),
    path('cadastrar-produto-rapido/', views.cadastrar_produto_rapido, name='cadastrar_produto_rapido'),
    path('confirmar-entrada/', views.confirmar_entrada, name='confirmar_entrada'),
    path('registrar-saida/', views.registrar_saida, name='registrar_saida'),
]
