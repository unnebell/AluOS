# Documentação do Sistema de Temas Personalizados - AluOS

Este documento descreve como o sistema de personalização de temas foi estruturado e implementado no ERP AluOS, permitindo que cada usuário selecione seu esquema de cores individual (Padrão Indigo, Modo Escuro, Verde Esmeralda ou Laranja AluOS) e tenha uma experiência visual consistente em todo o sistema.

---

## 1. Arquitetura Geral do Sistema

O sistema de temas baseia-se em uma arquitetura híbrida que une **persistência no banco de dados** (por usuário) com **injeção dinâmica de variáveis CSS** (`CSS Custom Properties`) no template base.

```mermaid
graph TD
    A[Usuário no Painel de Aparência] -->|Seleciona Tema| B[Requisição POST via AJAX]
    B -->|Salva no perfil| C[Banco de Dados: UserProfile]
    D[Navegação no ERP] -->|Carrega Página| E[Context Processor: company_settings]
    C -->|Obtém tema do Usuário| E
    E -->|Injeta no Contexto da View| F[Template base.html]
    F -->|Injeta bloco style específico| G[CSS: Variáveis e Overrides]
```

---

## 2. Camada de Persistência (Banco de Dados)

Cada usuário possui suas preferências salvas em seu perfil individual.
- **Model**: [UserProfile](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/app/auth/models.py) (`app.auth` / label `accounts`).
- **Campo**: `tema = models.CharField(max_length=20, default='padrao')`.
- **Migração**: Gerada e executada através do comando `makemigrations accounts` e `migrate`.

Quando o usuário altera o tema no painel de configurações, o salvamento é processado pela view [salvar_tema](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/app/configuracoes/views.py#L353-L364), que associa a escolha diretamente ao perfil (`request.user.profile`) do usuário autenticado.

---

## 3. Processamento de Contexto (Context Processor)

Para garantir que o tema seja carregado em absolutamente qualquer página acessada (sem a necessidade de alterar views individuais), estendemos o context processor global em [context_processors.py](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/app/configuracoes/context_processors.py):

```python
def company_settings(request):
    # 1. Carrega dados padrão e tema global da empresa (fallback)
    data = {
        'nome_fantasia': 'EBBEL',
        'tema': 'padrao',
        # ...
    }
    
    # 2. Se o usuário estiver logado, lê seu tema personalizado no banco
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
            data['tema'] = profile.tema  # Sobrescreve o tema global com o do usuário
        except Exception:
            pass
            
    return {'company_settings': data}
```

Isso disponibiliza a variável `company_settings.tema` dinamicamente para o motor de templates do Django em todas as requisições.

---

## 4. O Motor de Temas Reativos (HTML data-theme)

Para atingir escalabilidade absoluta e remover todos os blocos de `<style>` do template Django, passamos a usar o atributo nativo `data-theme` diretamente na tag `<html>` em [base.html](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/templates/base.html):

```html
<html lang="pt-BR" data-theme="{{ company_settings.tema|default:'padrao' }}">
```

Ao carregar a página, o navegador lê o atributo `data-theme` do HTML e aplica automaticamente as variáveis declaradas no arquivo CSS estático e global [global.css](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/static/css/global.css), centralizando a definição e evitando misturas de códigos CSS com lógica de templates Backend.

---

## 5. Escalabilidade e Declaração de Variáveis (global.css)

No [global.css](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/static/css/global.css), definimos os conjuntos de tokens de design para cada tema com seletores limpos:

```css
:root, [data-theme="padrao"] {
    --bg-color: #f8fafc;
    --card-bg: #ffffff;
    --border-color: #e2e8f0;
    --text-main: #0f172a;
    --text-muted: #64748b;
    --primary-color: #6366f1;
    --primary-hover: #4f46e5;
    /* ... variáveis de inputs e badges ... */
}

[data-theme="dark"] {
    --bg-color: #0f172a;
    --card-bg: #1e293b;
    --border-color: #334155;
    --text-main: #f8fafc;
    --text-muted: #94a3b8;
    --primary-color: #6366f1;
    --primary-hover: #4f46e5;
    /* ... variáveis de inputs e badges ... */
}

[data-theme="emerald"] {
    --bg-color: #f8fafc;
    --card-bg: #ffffff;
    --border-color: #e2e8f0;
    --text-main: #0f172a;
    --primary-color: #10b981;
    --primary-hover: #059669;
}

[data-theme="orange"] {
    --bg-color: #f8fafc;
    --card-bg: #ffffff;
    --border-color: #e2e8f0;
    --text-main: #0f172a;
    --primary-color: #f97316;
    --primary-hover: #ea580c;
}
```

Para estender a aplicação e criar um novo tema (por exemplo, `purple`), basta registrar o seletor correspondente com suas cores de preferência em [global.css](file:///c:/Users/Engenharia-TI/Documents/Github/AluOS/static/css/global.css):
```css
[data-theme="purple"] {
    --primary-color: #8b5cf6;
    --primary-hover: #7c3aed;
    /* ... outros tokens ... */
}
```
Não há necessidade de qualquer alteração adicional de código Python, banco de dados ou estrutura de templates Django!

---

## 6. Adaptação dos Componentes e Remoção de CSS inline com `!important`

Centralizamos a estilização de todos os componentes da aplicação (como menus, formulários, tabelas, inputs, cards, dropdowns customizados e modais) no arquivo estático global, direcionando as propriedades visuais para lerem as variáveis de tema.

Exemplo de adaptação de caixas e textos de componentes:
```css
.sidebar, .panel-card, .client-form-container, .custom-modal-card {
    background-color: var(--card-bg);
    border-color: var(--border-color);
    color: var(--text-main);
}
```

Isso garante que ao trocar de tema, **absolutamente todos os elementos adaptem suas cores e layouts instantaneamente**, eliminando a necessidade de sobrescrever inline estilos com `!important` dentro das páginas e mantendo a folha de estilos limpa e de fácil manutenção.
