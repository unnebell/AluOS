from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse

# Função de Login - Inicia a Sessão do Usuário
def login_view(request):
    # Se o usuário já estiver autenticado, redireciona para a dashboard
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        # Validação de campos preenchidos
        if not username or not password:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': 'Por favor, preencha todos os campos.'})

            messages.error(request, 'Por favor, preencha todos os campos.')
            return render(request, 'auth/login.html')

        # Tentativa de autenticação de usuário
        user = authenticate(request, username=username, password=password)

        if user is not None:
            # Sucesso, realiza login
            login(request, user)
            msg = f'Bem vindo de volta, {user.first_name or user.username}!'

            # Resposta para requisição AJAX (Fetch)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': msg,
                    'redirect_url': reverse('dashboard')
                })

            # Redireciona para a dashboard se for requisição normal
            return redirect('dashboard')
        
        else:
            # Credenciais inválidas
            msg_erro = 'Usuário ou senha inválidos.'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': msg_erro})
            messages.error(request, msg_erro)

    # Caso o método seja GET, apenas renderiza a página de login
    return render(request, 'auth/login.html')

# Função de Logout - Encerra a Sessão do Usuário
def logout_view(request):
    logout(request)
    # Redireciona de volta para a tela de login sem setar mensagens de sessão
    return redirect('auth')