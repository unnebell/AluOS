from django.urls import path
from . import views

urlpatterns = [
    path('', views.ordem_servico, name='ordem_servico')
]
