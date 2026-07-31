import os
import json
from django.conf import settings

def company_settings(request):
    settings_file = os.path.join(settings.BASE_DIR, 'media', 'company_settings.json')
    if os.path.exists(settings_file):
        try:
            with open(settings_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {'company_settings': data}
        except Exception:
            pass
            
    # Valores padrão iniciais do ERP
    return {
        'company_settings': {
            'razao_social': 'ESQUADRIAS E BOX BELEM LTDA',
            'nome_fantasia': 'EBBEL',
            'cnpj': '00.000.000/0001-00',
            'telefone': '(91) 3222-2222',
            'endereco': 'Belém - PA',
            'tema': 'padrao'
        }
    }
