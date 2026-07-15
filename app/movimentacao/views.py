from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required(login_url='auth')
def movimentacao(request):
    return render(request, 'movimentacao/movimentacao.html')
