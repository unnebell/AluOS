from django.urls import path
from . import views

urlpatterns = [
    path('', views.produtos, name='produtos'),
    path('criar/', views.produto_salvar, name='produto_criar'),
    path('detalhe/<int:pk>/', views.produto_detalhe, name='produto_detalhe'),
    path('editar/<int:pk>/', views.produto_salvar, name='produto_editar'),
    path('excluir/<int:pk>/', views.produto_excluir, name='produto_excluir'),
    path('estoque-baixo/', views.produtos_estoque_baixo, name='produtos_estoque_baixo'),
    path('pedidos-compra/', views.produtos_pedidos_compra, name='produtos_pedidos_compra'),
]
