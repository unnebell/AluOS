from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.models import User, Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth.hashers import make_password
from django.views.decorators.http import require_http_methods
from django.contrib import messages
import json
import os

# Importar modelos para contagem e estatísticas
from app.produtos.models import Movimentacao, HistoricoProduto
from app.movimentacao.models import RelatorioMovimentacao

# Mapeamento de permissões granulares por grupos lógicos para exibição na UI
PERMISSOES_MAPPING = {
    'produtos': [
        ('produtos', 'view_produto', 'Visualizar Catálogo e Estoque', 'Permite visualizar a lista de produtos, preços e saldos em estoque.'),
        ('produtos', 'pode_criar_produto', 'Criar Novos Produtos', 'Permite cadastrar novos produtos no catálogo.'),
        ('produtos', 'pode_editar_produto', 'Editar Produtos', 'Permite alterar preços, fórmulas, tamanhos e dados de produtos.'),
        ('produtos', 'pode_excluir_produto', 'Excluir Produtos', 'Permite deletar ou desativar produtos do catálogo.'),
        ('produtos', 'add_movimentacao', 'Registrar Entradas/Saídas', 'Permite registrar lançamentos manuais ou via XML de notas fiscais.'),
    ],
    'clientes': [
        ('clientes', 'view_cliente', 'Visualizar Clientes', 'Permite acessar a listagem e detalhes cadastrais de clientes.'),
        ('clientes', 'add_cliente', 'Cadastrar Clientes', 'Permite adicionar novos clientes ao sistema.'),
        ('clientes', 'change_cliente', 'Editar Clientes', 'Permite modificar dados cadastrais e contatos de clientes.'),
        ('clientes', 'delete_cliente', 'Excluir Clientes', 'Permite excluir registros de clientes do sistema.'),
        ('clientes', 'view_proposta', 'Visualizar Propostas', 'Permite visualizar orçamentos e propostas comerciais.'),
        ('clientes', 'add_proposta', 'Gerenciar Propostas e Financeiro', 'Permite criar propostas, anexar PDFs, lançar parcelas e comprovantes.'),
    ],
    'movimentacao_os': [
        ('movimentacao', 'view_relatoriomovimentacao', 'Visualizar Relatórios e Histórico', 'Permite visualizar relatórios emitidos e histórico de movimentações.'),
        ('movimentacao', 'add_relatoriomovimentacao', 'Gerar Relatórios e Conciliação', 'Permite emitir relatórios automáticos e conciliação de estoque físico.'),
        ('ordem_servico', 'view_ordemservico', 'Visualizar Ordens de Serviço', 'Permite visualizar a lista de ordens de serviço.'),
        ('ordem_servico', 'add_ordemservico', 'Gerenciar Ordens de Serviço', 'Permite criar, editar e encerrar ordens de serviço.'),
    ]
}


def get_or_create_permission(app_label, codename, name):
    """Garante que a permissão exista no banco de dados para associação segura."""
    perm = Permission.objects.filter(codename=codename).first()
    if not perm:
        try:
            content_type, _ = ContentType.objects.get_or_create(app_label=app_label, model=app_label)
            perm = Permission.objects.create(codename=codename, name=name, content_type=content_type)
        except Exception:
            pass
    return perm


@login_required(login_url='auth')
def configuracoes(request):
    usuarios = User.objects.all().order_by('-is_superuser', '-is_staff', 'username')
    total_ativos = usuarios.filter(is_active=True).count()
    return render(request, 'configuracoes/configuracoes.html', {
        'usuarios': usuarios,
        'total_ativos': total_ativos
    })


@login_required(login_url='auth')
def usuario_detalhe(request, pk):
    # Apenas superusuários ou administradores podem acessar esta página de edição granular
    if not request.user.is_superuser:
        messages.error(request, 'Acesso negado. Apenas administradores podem gerenciar permissões.')
        return redirect('configuracoes')

    user = get_object_or_404(User, pk=pk)
    
    # Montar dicionário indicando quais permissões o usuário possui ativas atualmente
    permissoes_usuario = set(user.user_permissions.values_list('codename', flat=True))
    
    # Se for superuser, ele tem todas as permissões ativas implicitamente
    is_admin_geral = user.is_superuser

    # Estruturar dados de permissões para o template
    permissoes_visual = {}
    for categoria, lista_perms in PERMISSOES_MAPPING.items():
        permissoes_visual[categoria] = []
        for app_label, codename, label_name, help_text in lista_perms:
            # Garantir existência no banco
            get_or_create_permission(app_label, codename, label_name)
            
            possui = is_admin_geral or (codename in permissoes_usuario)
            permissoes_visual[categoria].append({
                'app_label': app_label,
                'codename': codename,
                'name': label_name,
                'help_text': help_text,
                'possui': possui
            })

    # Histórico de atividades do usuário para a timeline
    logs = []
    # 1. Movimentações
    movs = Movimentacao.objects.filter(criado_por=user).select_related('produto')[:20]
    for m in movs:
        logs.append({
            'timestamp': m.created_at,
            'tipo': 'Movimentação',
            'tipo_classe': 'movimentacao',
            'descricao': f"Registrou {m.get_tipo_display().lower()} de {m.quantidade} {m.produto.unidade} do item '{m.produto.descricao}'."
        })
    # 2. Histórico de Alterações de Produtos
    hist = HistoricoProduto.objects.filter(usuario=user).select_related('produto')[:20]
    for h in hist:
        logs.append({
            'timestamp': h.timestamp,
            'tipo': 'Alteração de Produto',
            'tipo_classe': 'alteracao',
            'descricao': f"Alterou o campo '{h.campo}' do item '{h.produto.descricao}' (De '{h.valor_antigo}' para '{h.valor_novo}')."
        })
    # 3. Relatórios Gerados
    rels = RelatorioMovimentacao.objects.filter(usuario=user)[:20]
    for r in rels:
        logs.append({
            'timestamp': r.created_at,
            'tipo': 'Relatório Emitido',
            'tipo_classe': 'relatorio',
            'descricao': f"Gerou relatório do tipo '{r.get_tipo_periodo_display()}' contendo {len(r.dados_json)} itens."
        })
    # Ordenar logs por data/hora decrescente
    logs.sort(key=lambda x: x['timestamp'], reverse=True)
    logs = logs[:30] # Limitar a 30 itens na timeline

    return render(request, 'configuracoes/usuario_detalhe.html', {
        'target_user': user,
        'permissoes_visual': permissoes_visual,
        'logs': logs,
        'is_admin_geral': is_admin_geral
    })


@login_required(login_url='auth')
@require_http_methods(["POST"])
def salvar_usuario_detalhes(request, pk):
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'Acesso negado.'}, status=403)

    user = get_object_or_404(User, pk=pk)
    
    try:
        # Receber dados via JSON ou POST convencional
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST

        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        ativo = data.get('ativo')
        superuser = data.get('superuser')
        cargo = data.get('cargo', '').strip()
        
        # Tratar tipos booleanos que vem de formulários ou JSON
        if isinstance(ativo, str):
            ativo = ativo.lower() in ['true', 'on', '1']
        elif ativo is None:
            ativo = False

        if isinstance(superuser, str):
            superuser = superuser.lower() in ['true', 'on', '1']
        elif superuser is None:
            superuser = False

        if not username:
            return JsonResponse({'success': False, 'message': 'O nome de usuário é obrigatório.'}, status=400)

        # Impedir que o próprio administrador se desative ou remova seu superuser
        if user == request.user:
            if not ativo:
                return JsonResponse({'success': False, 'message': 'Você não pode desativar sua própria conta.'}, status=400)
            if not superuser:
                return JsonResponse({'success': False, 'message': 'Você não pode revogar seu próprio privilégio de administrador geral.'}, status=400)

        # Verificar duplicidade de username
        if User.objects.filter(username=username).exclude(id=user.id).exists():
            return JsonResponse({'success': False, 'message': 'Este nome de usuário já está em uso.'}, status=400)

        # Atualizar dados básicos
        user.username = username
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.is_active = ativo
        user.is_superuser = superuser
        user.is_staff = superuser or user.is_staff
        user.save()

        # Atualizar cargo no profile
        from app.auth.models import UserProfile
        profile, created = UserProfile.objects.get_or_create(user=user)
        profile.cargo = cargo if cargo else "Operador"
        profile.save()

        # Atualizar permissões se não for o superuser principal
        if not user.is_superuser or user != request.user:
            # Obter lista de codenames de permissões selecionadas do formulário
            permissoes_selecionadas = data.getlist('permissoes') if hasattr(data, 'getlist') else data.get('permissoes', [])
            
            # Limpar permissões anteriores e associar as novas
            user.user_permissions.clear()
            for codename in permissoes_selecionadas:
                perm = Permission.objects.filter(codename=codename).first()
                if perm:
                    user.user_permissions.add(perm)

            # Definir is_staff caso ele possua qualquer permissão no sistema (para dar acesso básico)
            user.is_staff = superuser or (len(permissoes_selecionadas) > 0)
            user.save()

        return JsonResponse({'success': True, 'message': 'Dados e permissões atualizados com sucesso!'})

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao salvar: {str(e)}'}, status=500)


@login_required(login_url='auth')
@require_http_methods(["POST"])
def salvar_usuario_senha(request, pk):
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'Acesso negado.'}, status=403)

    user = get_object_or_404(User, pk=pk)
    
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST

        senha = data.get('senha', '').strip()
        if not senha:
            return JsonResponse({'success': False, 'message': 'A nova senha não pode estar em branco.'}, status=400)

        user.password = make_password(senha)
        user.save()

        return JsonResponse({'success': True, 'message': f'Senha do usuário {user.username} redefinida com sucesso!'})

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao redefinir senha: {str(e)}'}, status=500)


@login_required(login_url='auth')
@require_http_methods(["POST"])
def excluir_usuario(request, pk):
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'Acesso negado.'}, status=403)

    user = get_object_or_404(User, pk=pk)

    # Impedir que o próprio administrador se exclua
    if user == request.user:
        return JsonResponse({'success': False, 'message': 'Você não pode excluir sua própria conta.'}, status=400)

    try:
        username = user.username
        user.delete()
        return JsonResponse({
            'success': True,
            'message': f'Usuário {username} excluído com sucesso!',
            'redirect_url': '/configuracoes/'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao excluir usuário: {str(e)}'}, status=500)


@login_required(login_url='auth')
@require_http_methods(["POST"])
def criar_usuario_novo(request):
    """View simples para criação inicial de um novo usuário."""
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'Acesso negado.'}, status=403)

    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST

        username = data.get('username', '').strip()
        senha = data.get('senha', '').strip()

        if not username or not senha:
            return JsonResponse({'success': False, 'message': 'Login e senha são obrigatórios.'}, status=400)

        if User.objects.filter(username=username).exists():
            return JsonResponse({'success': False, 'message': 'Este nome de usuário já está em uso.'}, status=400)

        user = User.objects.create(
            username=username,
            password=make_password(senha),
            is_active=True,
            is_staff=True
        )

        return JsonResponse({
            'success': True, 
            'message': 'Usuário criado com sucesso! Redirecionando para configurar permissões...',
            'redirect_url': f'/configuracoes/usuarios/{user.id}/'
        })

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao criar usuário: {str(e)}'}, status=500)


@login_required(login_url='auth')
@require_http_methods(["POST"])
def salvar_empresa(request):
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'Acesso negado.'}, status=403)

    try:
        data = json.loads(request.body)
        
        # Carrega dados atuais e mescla
        settings_file = os.path.join(settings.BASE_DIR, 'media', 'company_settings.json')
        os.makedirs(os.path.dirname(settings_file), exist_ok=True)
        
        current_data = {}
        if os.path.exists(settings_file):
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    current_data = json.load(f)
            except Exception:
                pass
                
        current_data.update({
            'razao_social': data.get('razao_social', '').strip(),
            'nome_fantasia': data.get('nome_fantasia', '').strip(),
            'cnpj': data.get('cnpj', '').strip(),
            'telefone': data.get('telefone', '').strip(),
            'endereco': data.get('endereco', '').strip(),
        })

        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(current_data, f, ensure_ascii=False, indent=4)

        return JsonResponse({'success': True, 'message': 'Dados da empresa salvos com sucesso!'})

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao salvar: {str(e)}'}, status=500)


@login_required(login_url='auth')
@require_http_methods(["POST"])
def salvar_tema(request):
    if not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'Acesso negado.'}, status=403)

    try:
        data = json.loads(request.body)
        tema = data.get('tema', 'padrao')
        
        settings_file = os.path.join(settings.BASE_DIR, 'media', 'company_settings.json')
        os.makedirs(os.path.dirname(settings_file), exist_ok=True)
        
        current_data = {}
        if os.path.exists(settings_file):
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    current_data = json.load(f)
            except Exception:
                pass
                
        current_data['tema'] = tema

        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(current_data, f, ensure_ascii=False, indent=4)

        return JsonResponse({'success': True, 'message': 'Tema de visualização atualizado com sucesso!'})

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao salvar: {str(e)}'}, status=500)
