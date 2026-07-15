from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required(login_url='auth')  # Redireciona a página de login caso não esteja logado
def dashboard(request):
    return render(request, 'core/dashboard.html')