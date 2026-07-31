from django.urls import path
from . import views

urlpatterns = [
    path('', views.configuracoes, name='configuracoes'),
    path('usuarios/criar/', views.criar_usuario_novo, name='configuracoes_criar_usuario'),
    path('usuarios/<int:pk>/', views.usuario_detalhe, name='configuracoes_usuario_detalhe'),
    path('usuarios/<int:pk>/salvar/', views.salvar_usuario_detalhes, name='configuracoes_salvar_usuario_detalhes'),
    path('usuarios/<int:pk>/senha/', views.salvar_usuario_senha, name='configuracoes_salvar_usuario_senha'),
    path('usuarios/<int:pk>/excluir/', views.excluir_usuario, name='configuracoes_excluir_usuario'),
    path('empresa/salvar/', views.salvar_empresa, name='configuracoes_salvar_empresa'),
    path('aparencia/salvar/', views.salvar_tema, name='configuracoes_salvar_tema'),
]
