import os
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone

import json
from app.produtos.models import Produto, Movimentacao
from app.movimentacao.models import RelatorioMovimentacao


def strip_namespaces(el):
    """
    Remove namespaces de todos os elementos para facilitar a busca
    usando tags simples como root.find('.//emit')
    """
    for elem in el.iter():
        if '}' in elem.tag:
            elem.tag = elem.tag.split('}', 1)[1]
    return el


@login_required(login_url='auth')
def movimentacao(request):
    # Carregar produtos cadastrados para o formulário de saída
    produtos = Produto.objects.filter(ativo=True).order_by('descricao')
    
    # Filtro de data padrão (Mês Atual)
    hoje = timezone.localtime(timezone.now())
    inicio_mes = hoje.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    filtro_tempo = request.GET.get('filtro_tempo', 'mes_atual')
    data_inicio = inicio_mes
    data_fim = hoje
    
    if filtro_tempo == 'hoje':
        data_inicio = hoje.replace(hour=0, minute=0, second=0, microsecond=0)
    elif filtro_tempo == 'semana':
        # Começo da semana (segunda-feira)
        dia_semana = hoje.weekday()
        data_inicio = hoje - timezone.timedelta(days=dia_semana)
        data_inicio = data_inicio.replace(hour=0, minute=0, second=0, microsecond=0)
    elif filtro_tempo == 'mes_anterior':
        # Mês anterior
        primeiro_dia_mes = hoje.replace(day=1)
        ultimo_dia_mes_anterior = primeiro_dia_mes - timezone.timedelta(days=1)
        data_inicio = ultimo_dia_mes_anterior.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        data_fim = ultimo_dia_mes_anterior.replace(hour=23, minute=59, second=59, microsecond=999999)
    elif filtro_tempo == 'todos':
        data_inicio = None
        data_fim = None
    elif filtro_tempo == 'custom':
        mes = request.GET.get('mes')
        ano = request.GET.get('ano')
        if mes and ano:
            try:
                data_inicio = datetime(int(ano), int(mes), 1)
                if int(mes) == 12:
                    data_fim = datetime(int(ano) + 1, 1, 1) - timezone.timedelta(seconds=1)
                else:
                    data_fim = datetime(int(ano), int(mes) + 1, 1) - timezone.timedelta(seconds=1)
                data_inicio = timezone.make_aware(data_inicio)
                data_fim = timezone.make_aware(data_fim)
            except ValueError:
                data_inicio = inicio_mes
                data_fim = hoje

    busca_nf = request.GET.get('busca_nf', '').strip()
    
    historico = Movimentacao.objects.all().select_related('produto', 'criado_por')
    if data_inicio:
        historico = historico.filter(created_at__gte=data_inicio)
    if data_fim:
        historico = historico.filter(created_at__lte=data_fim)
        
    if busca_nf:
        historico = historico.filter(
            Q(numero_nf__icontains=busca_nf) | 
            Q(fornecedor__icontains=busca_nf) |
            Q(produto__descricao__icontains=busca_nf)
        )
        
    relatorios = RelatorioMovimentacao.objects.all().select_related('usuario')
    
    # Listar arquivos XML na pasta nfe_xml via default_storage
    nfe_dir = 'nfe_xml'
    xml_files = []
    try:
        if default_storage.exists(nfe_dir):
            dirs, files = default_storage.listdir(nfe_dir)
            for f_name in files:
                if f_name.endswith('.xml'):
                    caminho = os.path.join(nfe_dir, f_name)
                    try:
                        try:
                            size_bytes = default_storage.size(caminho)
                        except Exception:
                            size_bytes = 0
                            
                        try:
                            dt_mod = default_storage.get_modified_time(caminho)
                            if timezone.is_naive(dt_mod):
                                dt_mod = timezone.make_aware(dt_mod)
                        except Exception:
                            dt_mod = timezone.now()
                            
                        xml_files.append({
                            'name': f_name,
                            'size_kb': round(size_bytes / 1024, 1),
                            'uploaded_at': dt_mod,
                        })
                    except Exception:
                        pass
            xml_files.sort(key=lambda x: x['uploaded_at'], reverse=True)
    except Exception as e:
        print(f"Erro ao listar arquivos XML do storage: {e}")

    context = {
        'produtos': produtos,
        'historico': historico,
        'filtro_tempo': filtro_tempo,
        'mes_atual': hoje.month,
        'ano_atual': hoje.year,
        'selected_mes': request.GET.get('mes', str(hoje.month)),
        'selected_ano': request.GET.get('ano', str(hoje.year)),
        'relatorios': relatorios,
        'xml_files': xml_files,
        'busca_nf': busca_nf,
    }
    return render(request, 'movimentacao/movimentacao.html', context)


@login_required(login_url='auth')
def processar_xml_nf(request):
    """
    Processa um arquivo XML de NF-e enviado diretamente por upload
    ou busca por chave/número de NF na pasta local 'media/nfe_xml/'.
    """
    xml_content = None
    filename_used = ""

    if request.method == 'POST':
        # 1. Caso seja upload direto de arquivo XML
        if 'xml_file' in request.FILES:
            xml_file = request.FILES['xml_file']
            xml_content = xml_file.read()
            filename_used = xml_file.name
        else:
            # 2. Caso seja busca por número/chave de acesso
            identificador = request.POST.get('identificador', '').strip()
            if not identificador:
                return JsonResponse({'success': False, 'message': 'Nenhum arquivo enviado ou identificador informado.'}, status=400)
            
            # Pasta onde os XMLs reais devem estar localizados
            nfe_dir = 'nfe_xml'
            
            # Procurar arquivo com o nome exato
            caminhos_busca = [
                os.path.join(nfe_dir, f"{identificador}.xml"),
                os.path.join(nfe_dir, f"{identificador}"),
            ]
            
            # Se for chave de acesso, pode ter espaços ou traços, limpa-se
            identificador_limpo = identificador.replace(" ", "").replace("-", "")
            caminhos_busca.append(os.path.join(nfe_dir, f"{identificador_limpo}.xml"))
            
            # Procurar também por número da nota dentro da pasta
            encontrado = False
            for caminho in caminhos_busca:
                if default_storage.exists(caminho):
                    try:
                        with default_storage.open(caminho, 'rb') as f:
                            xml_content = f.read()
                            filename_used = os.path.basename(caminho)
                            encontrado = True
                            break
                    except Exception as e:
                        print(f"Erro ao abrir arquivo {caminho} via storage: {e}")
            
            if not encontrado:
                try:
                    if default_storage.exists(nfe_dir):
                        dirs, files = default_storage.listdir(nfe_dir)
                        for f_name in files:
                            if f_name.endswith('.xml') and (identificador in f_name or identificador_limpo in f_name):
                                caminho = os.path.join(nfe_dir, f_name)
                                with default_storage.open(caminho, 'rb') as f:
                                    xml_content = f.read()
                                    filename_used = f_name
                                    encontrado = True
                                    break
                except Exception as e:
                    print(f"Erro ao listar diretório {nfe_dir} no storage: {e}")
            
            if not encontrado:
                return JsonResponse({
                    'success': False, 
                    'message': f'Arquivo XML para a nota/chave "{identificador}" não foi encontrado no servidor de armazenamento. Faça o upload do arquivo diretamente.'
                }, status=404)

    if not xml_content:
        return JsonResponse({'success': False, 'message': 'Nenhum XML fornecido.'}, status=400)

    try:
        root = ET.fromstring(xml_content)
        root = strip_namespaces(root)

        # Extrair cabeçalho e dados do emitente
        nNF = root.find('.//ide/nNF')
        nNF = nNF.text if nNF is not None else "Desconhecido"

        dhEmi = root.find('.//ide/dhEmi')
        if dhEmi is not None:
            data_nf = dhEmi.text[:10]  # Pega YYYY-MM-DD
        else:
            data_nf = timezone.localdate().strftime('%Y-%m-%d')

        emitente_nome = root.find('.//emit/xNome')
        emitente_nome = emitente_nome.text if emitente_nome is not None else "Fornecedor Não Identificado"
        
        emitente_cnpj = root.find('.//emit/CNPJ')
        emitente_cnpj = emitente_cnpj.text if emitente_cnpj is not None else ""

        valor_total_el = root.find('.//total/ICMSTot/vNF')
        valor_total = float(valor_total_el.text) if valor_total_el is not None else 0.0

        # Chave de acesso (geralmente no infNfe Id="NFe352...")
        infNfe = root.find('.//infNfe')
        chave_acesso = ""
        if infNfe is not None and 'Id' in infNfe.attrib:
            chave_acesso = infNfe.attrib['Id'].replace('NFe', '')

        # Se foi upload de arquivo direto, salvar o XML com nome padronizado baseado no emitente e nº da NF
        if 'xml_file' in request.FILES:
            import re
            clean_name = re.sub(r'[^a-zA-Z0-9]', '_', emitente_nome)
            filename_used = f"{clean_name}_NF_{nNF}.xml"
            nfe_dir = 'nfe_xml'
            try:
                path = os.path.join(nfe_dir, filename_used)
                if not default_storage.exists(path):
                    default_storage.save(path, ContentFile(xml_content))
            except Exception as e:
                print(f"Erro ao salvar arquivo XML padronizado no storage: {e}")

        # Verificar se já existe movimentação de entrada para esta NF + Fornecedor
        if nNF and nNF != "Desconhecido":
            if Movimentacao.objects.filter(tipo='entrada', numero_nf=nNF, fornecedor=emitente_nome).exists():
                return JsonResponse({
                    'success': False,
                    'message': f'NF {nNF} já lançada no sistema.'
                }, status=400)

        # Processar itens
        itens = []
        elementos_det = root.findall('.//det')
        for det in elementos_det:
            prod_el = det.find('prod')
            if prod_el is None:
                continue

            cProd = prod_el.find('cProd')
            cProd = cProd.text if cProd is not None else ""
            
            xProd = prod_el.find('xProd')
            xProd = xProd.text if xProd is not None else ""

            uCom = prod_el.find('uCom')
            uCom = uCom.text if uCom is not None else "un"

            qCom = prod_el.find('qCom')
            qCom = float(qCom.text) if qCom is not None else 0.0

            vUnCom = prod_el.find('vUnCom')
            vUnCom = float(vUnCom.text) if vUnCom is not None else 0.0

            # Verificar se já existe no banco
            # Busca prioritária por id_fabricante
            produto_banco = None
            if cProd:
                produto_banco = Produto.objects.filter(id_fabricante=cProd, ativo=True).first()
            if not produto_banco and xProd:
                produto_banco = Produto.objects.filter(descricao__iexact=xProd, ativo=True).first()

            itens.append({
                'codigo_xml': cProd,
                'descricao': xProd,
                'unidade': uCom,
                'quantidade': qCom,
                'preco_custo': vUnCom,
                'cadastrado': produto_banco is not None,
                'produto_id': produto_banco.id if produto_banco else None,
                'estoque_atual': produto_banco.quantidade if produto_banco else 0,
            })

        return JsonResponse({
            'success': True,
            'filename': filename_used,
            'numero_nf': nNF,
            'data_nf': data_nf,
            'fornecedor': emitente_nome,
            'cnpj': emitente_cnpj,
            'valor_total': valor_total,
            'chave_acesso': chave_acesso,
            'itens': itens
        })

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao ler XML: {str(e)}'}, status=400)


@login_required(login_url='auth')
def cadastrar_produto_rapido(request):
    """
    Cadastra um produto de forma rápida (1 clique) a partir dos dados da NF.
    """
    if request.method == 'POST':
        if not request.user.has_perm('produtos.pode_criar_produto'):
            return JsonResponse({'success': False, 'message': 'Sem permissão para cadastrar produtos.'}, status=403)

        id_fabricante = request.POST.get('codigo_xml', '').strip()
        descricao = request.POST.get('descricao', '').strip()
        unidade = request.POST.get('unidade', 'un').strip()
        preco_custo_str = request.POST.get('preco_custo', '0')
        
        # Como é cadastro rápido, inferimos alguns padrões ou usamos vazios
        fabricante = request.POST.get('fabricante', '').strip() or 'Importado NF'
        acabamento = request.POST.get('acabamento', '').strip() or 'Padrão'
        
        try:
            preco_custo = Decimal(preco_custo_str.replace(',', '.')).quantize(Decimal('0.01'))
        except Exception:
            preco_custo = Decimal('0.00')

        # Regra de margem simples ou fórmula de venda padrão
        preco_venda = (preco_custo * Decimal('2.5')).quantize(Decimal('0.01'))

        produto = Produto(
            id_fabricante=id_fabricante or None,
            fabricante=fabricante,
            descricao=descricao,
            acabamento=acabamento,
            unidade=unidade,
            quantidade=0,  # Começa com zero, a entrada efetiva adicionará depois
            preco_custo=preco_custo,
            preco_venda=preco_venda,
            formula_venda="custo * 2.5",
            criado_por=request.user,
            atualizado_por=request.user
        )

        try:
            with transaction.atomic():
                produto.save()
            return JsonResponse({
                'success': True,
                'message': f'Produto "{descricao}" cadastrado com sucesso!',
                'produto_id': produto.id
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao salvar produto: {str(e)}'}, status=400)

    return JsonResponse({'success': False, 'message': 'Método inválido.'}, status=405)


@login_required(login_url='auth')
def confirmar_entrada(request):
    """
    Confirma o recebimento físico e adiciona as quantidades ao estoque.
    """
    if request.method == 'POST':
        import json
        try:
            data = json.loads(request.body)
        except Exception:
            return JsonResponse({'success': False, 'message': 'Corpo da requisição inválido.'}, status=400)

        numero_nf = data.get('numero_nf')
        fornecedor = data.get('fornecedor')
        data_nf_str = data.get('data_nf')
        valor_total = data.get('valor_total', 0)
        itens = data.get('itens', [])

        if not itens:
            return JsonResponse({'success': False, 'message': 'A nota fiscal não contém itens para entrada.'}, status=400)

        # Verificar se já existe movimentação de entrada para esta NF + Fornecedor
        if numero_nf and fornecedor:
            if Movimentacao.objects.filter(tipo='entrada', numero_nf=numero_nf, fornecedor=fornecedor).exists():
                return JsonResponse({
                    'success': False,
                    'message': f'NF {numero_nf} já lançada no sistema.'
                }, status=400)

        try:
            data_nf = datetime.strptime(data_nf_str, '%Y-%m-%d').date() if data_nf_str else timezone.localdate()
        except ValueError:
            data_nf = timezone.localdate()

        erros = []
        movimentacoes_criadas = []

        try:
            with transaction.atomic():
                for item in itens:
                    produto_id = item.get('produto_id')
                    quantidade = int(item.get('quantidade', 0))
                    is_new = item.get('is_new', False)

                    if is_new:
                        codigo_xml = item.get('codigo_xml', '').strip()
                        descricao_item = item.get('descricao', '').strip()
                        unidade_item = item.get('unidade', 'un').strip()
                        try:
                            preco_custo_val = Decimal(str(item.get('preco_custo', 0))).quantize(Decimal('0.01'))
                        except Exception:
                            preco_custo_val = Decimal('0.00')
                        preco_venda_val = (preco_custo_val * Decimal('2.5')).quantize(Decimal('0.01'))
                        
                        produto = Produto(
                            id_fabricante=codigo_xml or None,
                            fabricante=fornecedor or 'Importado NF',
                            descricao=descricao_item,
                            acabamento='Padrão',
                            unidade=unidade_item,
                            quantidade=0,
                            preco_custo=preco_custo_val,
                            preco_venda=preco_venda_val,
                            formula_venda="custo * 2.5",
                            criado_por=request.user,
                            atualizado_por=request.user
                        )
                        produto.save()
                        produto_id = produto.id
                    else:
                        if not produto_id:
                            erros.append(f"Produto '{item.get('descricao')}' precisa estar cadastrado antes de confirmar a entrada.")
                            continue

                    if quantidade <= 0:
                        continue

                    # Obter produto do banco
                    produto = Produto.objects.select_for_update().get(id=produto_id)
                    
                    # Criar registro de Movimentação
                    mov = Movimentacao(
                        produto=produto,
                        tipo='entrada',
                        quantidade=quantidade,
                        criado_por=request.user,
                        numero_nf=numero_nf,
                        fornecedor=fornecedor,
                        data_nf=data_nf,
                        data_contabil=timezone.localdate(),
                        data_lancamento=timezone.localdate(),
                        valor=(Decimal(str(item.get('preco_custo', 0))) * quantidade).quantize(Decimal('0.01'))
                    )
                    mov.save()  # O save já atualiza a quantidade do produto e salva
                    movimentacoes_criadas.append(mov)

            if erros:
                return JsonResponse({'success': False, 'message': '; '.join(erros)}, status=400)

            return JsonResponse({
                'success': True,
                'message': f'Entrada da NF {numero_nf} realizada com sucesso! {len(movimentacoes_criadas)} itens atualizados.'
            })

        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao processar entrada: {str(e)}'}, status=500)

    return JsonResponse({'success': False, 'message': 'Método inválido.'}, status=405)
@login_required(login_url='auth')
def registrar_saida(request):
    """
    Registra saídas físicas manuais de múltiplos produtos/serviços de estoque.
    """
    if request.method == 'POST':
        import json
        try:
            # Tenta carregar JSON ou fallback para POST tradicional
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
        except Exception:
            return JsonResponse({'success': False, 'message': 'Corpo da requisição inválido.'}, status=400)

        sr_a = data.get('sr_a', '').strip()
        obra = data.get('obra', '').strip()
        endereco = data.get('endereco', '').strip()
        ordem_servico = data.get('ordem_servico', '').strip()
        data_saida_str = data.get('data_saida')
        itens = data.get('itens', [])

        if not sr_a or not obra:
            return JsonResponse({'success': False, 'message': 'Preencha os campos obrigatórios: Sr(a) e Obra.'}, status=400)

        if not itens:
            return JsonResponse({'success': False, 'message': 'Adicione pelo menos um item para registrar a saída.'}, status=400)

        try:
            data_saida = datetime.strptime(data_saida_str, '%Y-%m-%d').date() if data_saida_str else timezone.localdate()
        except ValueError:
            data_saida = timezone.localdate()

        destino_completo = f"Obra: {obra} | Sr(a): {sr_a}"
        if endereco:
            destino_completo += f" | End: {endereco}"
        if ordem_servico:
            destino_completo += f" | OS: {ordem_servico}"

        erros = []
        movimentacoes_efetuadas = []

        try:
            with transaction.atomic():
                for index, item in enumerate(itens):
                    tipo = item.get('tipo', 'produto')
                    quantidade = int(item.get('quantidade', 0))
                    
                    if quantidade <= 0:
                        erros.append(f"Item #{index+1}: A quantidade deve ser maior que zero.")
                        continue

                    if tipo == 'produto':
                        produto_id = item.get('produto_id')
                        if not produto_id:
                            erros.append(f"Item #{index+1}: Produto não selecionado.")
                            continue

                        try:
                            produto = Produto.objects.select_for_update().get(id=produto_id)
                        except Produto.DoesNotExist:
                            erros.append(f"Item #{index+1}: Produto ID {produto_id} não encontrado.")
                            continue

                        if produto.quantidade < quantidade:
                            erros.append(f"Item #{index+1}: Saldo insuficiente para '{produto.descricao}' (Disponível: {produto.quantidade} {produto.unidade}).")
                            continue

                        # Registrar movimentação real de estoque
                        mov = Movimentacao(
                            produto=produto,
                            tipo='saida',
                            quantidade=quantidade,
                            criado_por=request.user,
                            data_saida=data_saida,
                            destino=destino_completo
                        )
                        mov.save()
                        movimentacoes_efetuadas.append(f"{quantidade} {produto.unidade} de {produto.descricao}")

            if erros:
                return JsonResponse({'success': False, 'message': ' | '.join(erros)}, status=400)

            return JsonResponse({
                'success': True,
                'message': f'Saída registrada com sucesso para {len(movimentacoes_efetuadas)} produtos!',
                'document_data': {
                    'sr_a': sr_a,
                    'obra': obra,
                    'endereco': endereco,
                    'ordem_servico': ordem_servico,
                    'data_saida': data_saida.strftime('%d/%m/%Y'),
                    'itens': itens
                }
            })

        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao processar saída: {str(e)}'}, status=500)

    return JsonResponse({'success': False, 'message': 'Método inválido.'}, status=405)


@login_required(login_url='auth')
def gerar_relatorio(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método inválido.'}, status=405)
    
    try:
        data = json.loads(request.body)
        tipo_periodo = data.get('tipo_periodo', 'diario').strip().lower()
        if tipo_periodo not in ['diario', 'semanal', 'quinzenal']:
            return JsonResponse({'success': False, 'message': 'Período inválido.'}, status=400)

        hoje = timezone.localtime(timezone.now())
        
        # Define o início do período
        if tipo_periodo == 'diario':
            data_inicio = hoje - timezone.timedelta(days=1)
        elif tipo_periodo == 'semanal':
            data_inicio = hoje - timezone.timedelta(days=7)
        else: # quinzenal
            data_inicio = hoje - timezone.timedelta(days=15)

        # Buscar todos os produtos ativos
        produtos = Produto.objects.filter(ativo=True).order_by('descricao')
        relatorio_itens = []

        for prod in produtos:
            # Buscar movimentações do produto neste período
            movs = Movimentacao.objects.filter(
                produto=prod,
                created_at__gte=data_inicio,
                created_at__lte=hoje
            )
            
            total_entradas = sum(m.quantidade for m in movs if m.tipo == 'entrada')
            total_saidas = sum(m.quantidade for m in movs if m.tipo == 'saida')
            
            qtd_atual = prod.quantidade
            qtd_inicial = qtd_atual - total_entradas + total_saidas
            variacao = total_entradas - total_saidas
            
            # Status e Giro
            if qtd_atual <= 0:
                status = 'Crítico (Sem Estoque)'
                status_color = '#ef4444' # vermelho
            elif qtd_atual < 10:
                status = 'Alerta (Estoque Baixo)'
                status_color = '#f59e0b' # laranja
            elif total_saidas > 30:
                status = 'Giro Alto'
                status_color = '#10b981' # verde
            elif total_entradas == 0 and total_saidas == 0:
                status = 'Sem Giro'
                status_color = '#64748b' # cinza
            else:
                status = 'Estável'
                status_color = '#3b82f6' # azul

            # Giro percentual de variação de consumo
            if qtd_inicial > 0:
                giro_perc = round((total_saidas / qtd_inicial) * 100, 1)
            else:
                giro_perc = 100.0 if total_saidas > 0 else 0.0

            relatorio_itens.append({
                'id': prod.id,
                'codigo': prod.id_fabricante or 'N/D',
                'descricao': prod.descricao,
                'unidade': prod.unidade,
                'qtd_inicial': qtd_inicial,
                'entradas': total_entradas,
                'saidas': total_saidas,
                'qtd_atual': qtd_atual,
                'variacao': variacao,
                'giro_perc': giro_perc,
                'status': status,
                'status_color': status_color
            })

        # Criar e salvar o relatório no banco
        relatorio = RelatorioMovimentacao.objects.create(
            tipo_periodo=tipo_periodo,
            data_inicio=data_inicio.date(),
            data_fim=hoje.date(),
            dados_json=relatorio_itens,
            usuario=request.user
        )

        return JsonResponse({
            'success': True,
            'message': 'Relatório de movimentação executado com sucesso!',
            'relatorio_id': relatorio.id
        })

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao gerar relatório: {str(e)}'}, status=500)


@login_required(login_url='auth')
def detalhe_relatorio(request, pk):
    relatorio = get_object_or_404(RelatorioMovimentacao, pk=pk)
    context = {
        'relatorio': relatorio,
        'itens': relatorio.dados_json
    }
    return render(request, 'movimentacao/detalhe_relatorio.html', context)


@login_required(login_url='auth')
def conferencia_estoque(request):
    periodo = request.GET.get('periodo', 'diario').strip().lower()
    if periodo not in ['diario', 'semanal', 'mensal']:
        periodo = 'diario'
        
    hoje = timezone.localtime(timezone.now()).date()
    
    if periodo == 'diario':
        # Dia anterior
        data_inicio = hoje - timezone.timedelta(days=1)
        data_fim = data_inicio
        periodo_label = f"Diário (Dia Anterior: {data_inicio.strftime('%d/%m/%Y')})"
    elif periodo == 'semanal':
        # Segunda a sexta da semana anterior
        dias_ate_segunda_anterior = hoje.weekday() + 7
        data_inicio = hoje - timezone.timedelta(days=dias_ate_segunda_anterior)
        data_fim = data_inicio + timezone.timedelta(days=4)
        periodo_label = f"Semanal (Segunda a Sexta anterior: {data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')})"
    else: # mensal
        # Mês anterior
        primeiro_dia_mes_atual = hoje.replace(day=1)
        data_fim = primeiro_dia_mes_atual - timezone.timedelta(days=1)
        data_inicio = data_fim.replace(day=1)
        meses_pt = {
            1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
            5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
            9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
        }
        periodo_label = f"Mensal (Mês Anterior: {meses_pt[data_inicio.month]}/{data_inicio.year})"

    # Buscar todas as movimentações ocorridas neste período
    movs_qs = Movimentacao.objects.filter(
        created_at__date__gte=data_inicio,
        created_at__date__lte=data_fim
    )
    if periodo == 'mensal':
        # Conta a saída do mês anterior
        movs_qs = movs_qs.filter(tipo='saida')
        
    # Agrupar por produto
    produto_ids = movs_qs.values_list('produto_id', flat=True).distinct()
    produtos = Produto.objects.filter(id__in=produto_ids, ativo=True).order_by('descricao')
    
    produtos_dados = []
    for prod in produtos:
        prod_movs = movs_qs.filter(produto=prod)
        total_entradas = sum(m.whitespace_stripped_qty if hasattr(m, 'whitespace_stripped_qty') else m.quantidade for m in prod_movs if m.tipo == 'entrada')
        # Wait, using normal m.quantidade is safer
        total_entradas = sum(m.quantidade for m in prod_movs if m.tipo == 'entrada')
        total_saidas = sum(m.quantidade for m in prod_movs if m.tipo == 'saida')
        
        net_mov = total_entradas - total_saidas
        if net_mov > 0:
            mov_str = f"+{net_mov}"
        elif net_mov < 0:
            mov_str = f"-{abs(net_mov)}"
        else:
            mov_str = "0"
            
        produtos_dados.append({
            'id': prod.id,
            'codigo': prod.id,
            'id_fabricante': prod.id_fabricante or 'N/D',
            'localizacao': prod.localizacao or 'N/D',
            'descricao': prod.descricao,
            'unidade': prod.unidade,
            'movimentacao': mov_str,
            'quantidade_estoque': prod.quantidade,
        })
        
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            itens_enviados = data.get('itens', [])
            
            relatorio_itens = []
            
            for item in itens_enviados:
                prod_id = item.get('produto_id')
                qtd_fisica = item.get('quantidade_fisica')
                observacao = item.get('observacao', '').strip()
                mov_val = item.get('movimentacao', '0')
                
                prod = get_object_or_404(Produto, pk=prod_id)
                qtd_sistema = prod.quantidade
                
                val_fisico = int(qtd_fisica) if (qtd_fisica is not None and str(qtd_fisica).strip() != '') else None
                diferenca = (val_fisico - qtd_sistema) if val_fisico is not None else 0
                
                relatorio_itens.append({
                    'id': prod.id,
                    'codigo': prod.id,
                    'id_fabricante': prod.id_fabricante or 'N/D',
                    'localizacao': prod.localizacao or 'N/D',
                    'descricao': prod.descricao,
                    'unidade': prod.unidade,
                    'movimentacao': mov_val,
                    'qtd_sistema': qtd_sistema,
                    'qtd_fisica': val_fisico,
                    'diferenca': diferenca,
                    'observacao': observacao,
                })
                
            # Cria o relatório manual
            relatorio = RelatorioMovimentacao.objects.create(
                tipo_periodo='manual',
                data_inicio=data_inicio,
                data_fim=data_fim,
                dados_json=relatorio_itens,
                usuario=request.user
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Conferência de estoque salva com sucesso!',
                'relatorio_id': relatorio.id
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Erro ao salvar conferência: {str(e)}'}, status=500)
            
    context = {
        'produtos': produtos_dados,
        'hoje': hoje,
        'periodo': periodo,
        'periodo_label': periodo_label,
    }
    return render(request, 'movimentacao/conferencia_estoque.html', context)


@login_required(login_url='auth')
def ajustar_estoque_conferencia(request, pk):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método inválido.'}, status=405)
        
    try:
        relatorio = get_object_or_404(RelatorioMovimentacao, pk=pk)
        if relatorio.tipo_periodo != 'manual':
            return JsonResponse({'success': False, 'message': 'Este relatório não permite ajuste manual.'}, status=400)
            
        if relatorio.ajustado:
            return JsonResponse({'success': False, 'message': 'O ajuste para esta conferência já foi realizado.'}, status=400)
            
        data = json.loads(request.body)
        decisoes = data.get('decisoes', {}) # formato: { "produto_id": "fisico" ou "sistema" }
        
        with transaction.atomic():
            for item in relatorio.dados_json:
                prod_id = str(item['id'])
                decisao = decisoes.get(prod_id, 'sistema') # Padrão: manter sistema se não especificado
                
                if decisao == 'fisico':
                    prod = get_object_or_404(Produto, pk=item['id'])
                    diferenca = item.get('diferenca', 0)
                    
                    if diferenca < 0:
                        Movimentacao.objects.create(
                            produto=prod,
                            tipo='saida',
                            quantidade=abs(diferenca),
                            destino=f"Ajuste de Inventário (Conferência nº {relatorio.id})",
                            criado_por=request.user,
                            data_saida=timezone.localtime(timezone.now()).date()
                        )
                    elif diferenca > 0:
                        Movimentacao.objects.create(
                            produto=prod,
                            tipo='entrada',
                            quantidade=diferenca,
                            fornecedor=f"Ajuste de Inventário (Conferência nº {relatorio.id})",
                            criado_por=request.user,
                            data_contabil=timezone.localtime(timezone.now()).date()
                        )
            
            relatorio.ajustado = True
            relatorio.save()
            
            
        return JsonResponse({
            'success': True,
            'message': 'Estoque conciliado e ajustado com sucesso no sistema!'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Erro ao processar ajuste: {str(e)}'}, status=500)


@login_required(login_url='auth')
def download_xml_nf(request, filename):
    """
    Permite o download seguro de um arquivo XML de nota fiscal armazenado no storage em nfe_xml.
    """
    nfe_dir = 'nfe_xml'
    filepath = os.path.join(nfe_dir, filename)
    
    # Prevenir Directory Traversal / Path Injection
    basename = os.path.basename(filepath)
    safe_filepath = os.path.join(nfe_dir, basename)
    
    if default_storage.exists(safe_filepath) and basename.endswith('.xml'):
        from django.http import FileResponse
        response = FileResponse(default_storage.open(safe_filepath, 'rb'), content_type='application/xml')
        response['Content-Disposition'] = f'attachment; filename="{basename}"'
        return response
    else:
        from django.http import Http404
        raise Http404("Arquivo não encontrado ou formato inválido.")


@login_required(login_url='auth')
def exportar_relatorio_csv(request, pk):
    import csv
    from django.http import HttpResponse
    
    relatorio = get_object_or_404(RelatorioMovimentacao, pk=pk)
    
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="relatorio_{relatorio.tipo_periodo}_{relatorio.id}.csv"'
    
    # UTF-8 BOM para garantir compatibilidade de acentos no Excel
    response.write(b'\xef\xbb\xbf')
    
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['ITEM', 'COD. FAB', 'DESCRIÇÃO', 'ENTRADA', 'SAÍDA', 'SISTEMA', 'FÍSICO', 'OBSERVAÇÃO'])
    
    for index, item in enumerate(relatorio.dados_json):
        if relatorio.tipo_periodo == 'manual':
            mov = item.get('movimentacao', '0')
            entrada = mov.replace('+', '') if '+' in mov else '0'
            saida = mov.replace('-', '') if '-' in mov else '0'
            sistema = item.get('qtd_sistema', 0)
            fisico = item.get('qtd_fisica')
            if fisico is None:
                fisico = ''
            obs = item.get('observacao', '')
        else:
            entrada = item.get('entradas', 0)
            saida = item.get('saidas', 0)
            sistema = item.get('qtd_atual', 0)
            fisico = ''
            obs = item.get('status', '')
            
        writer.writerow([
            index + 1,
            item.get('id_fabricante', item.get('codigo', 'N/D')),
            item.get('descricao', '').upper(),
            entrada,
            saida,
            sistema,
            fisico,
            obs
        ])
        
    return response
