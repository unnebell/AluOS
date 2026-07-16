from django.urls import path
from . import views

urlpatterns = [
    path('', views.clientes, name='clientes'),
    path('novo/', views.cliente_novo, name='cliente_novo'),
]
