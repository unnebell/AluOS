from django.urls import path
from . import views

urlpatterns = [
    path('', views.movimentacao, name='movimentacao'),
    path('processar-xml/', views.processar_xml_nf, name='processar_xml_nf'),
    path('cadastrar-produto-rapido/', views.cadastrar_produto_rapido, name='cadastrar_produto_rapido'),
    path('confirmar-entrada/', views.confirmar_entrada, name='confirmar_entrada'),
    path('registrar-saida/', views.registrar_saida, name='registrar_saida'),
    path('relatorios/gerar/', views.gerar_relatorio, name='gerar_relatorio'),
    path('relatorios/conferencia/', views.conferencia_estoque, name='conferencia_estoque'),
    path('relatorios/<int:pk>/', views.detalhe_relatorio, name='detalhe_relatorio'),
    path('relatorios/<int:pk>/ajustar/', views.ajustar_estoque_conferencia, name='ajustar_estoque_conferencia'),
    path('relatorios/<int:pk>/exportar-csv/', views.exportar_relatorio_csv, name='exportar_relatorio_csv'),
    path('download-xml/<str:filename>/', views.download_xml_nf, name='download_xml_nf'),
]
