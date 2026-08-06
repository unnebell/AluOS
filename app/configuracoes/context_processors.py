import os
import json
from django.conf import settings

def company_settings(request):
    settings_file = os.path.join(settings.BASE_DIR, 'media', 'company_settings.json')
    data = {
        'razao_social': 'ESQUADRIAS E BOX BELEM LTDA',
        'nome_fantasia': 'EBBEL',
        'cnpj': '00.000.000/0001-00',
        'telefone': '(91) 3222-2222',
        'endereco': 'Belém - PA',
        'tema': 'padrao'
    }
    if os.path.exists(settings_file):
        try:
            with open(settings_file, 'r', encoding='utf-8') as f:
                data.update(json.load(f))
        except Exception:
            pass
            
    # Se o usuário estiver autenticado, tenta obter o tema personalizado do seu perfil
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            data['tema'] = profile.tema
        except Exception:
            pass
            
    return {'company_settings': data}
