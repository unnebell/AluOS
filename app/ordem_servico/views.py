from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required(login_url='auth')
def ordem_servico(request):
    return render(request, 'ordem_servico/ordem_servico.html')
