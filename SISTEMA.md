# Sistema AluOS - Documentação de Funcionamento Interno

Este documento detalha minuciosamente o funcionamento técnico do **AluOS**, um sistema de gestão comercial e de estoque desenvolvido em **Python 3 / Django**.

---

## 💻 Arquitetura Geral

O projeto é estruturado utilizando o padrão de arquitetura **MVT (Model-View-Template)** do Django. Ele está dividido em aplicativos modulares para manter a responsabilidade única de cada componente:

```mermaid
graph TD
    A[Core / Dashboard] --> B[Clientes & Propostas]
    A --> C[Produtos & Estoque]
    A --> D[Movimentações]
    A --> E[Ordem de Serviço]
    A --> F[Autenticação & Controle de Acesso]
```

- **`app/auth/`**: Gerencia a autenticação de usuários (sessões, login via AJAX/JSON e logout).
- **`app/clientes/`**: Responsável pelo cadastro de clientes, controle de propostas, fluxos de pagamentos, parcelas e gerenciamento físico de arquivos anexados (PDFs de propostas e comprovantes).
- **`app/produtos/`**: Gerencia o catálogo de produtos, cálculo de preços (fórmula de venda), controle de estoque e auditoria (histórico de modificações de produtos).
- **`app/movimentacao/`**: Responsável pela geração de relatórios de movimentação consolidados (diários, semanais, manuais, etc.).
- **`app/ordem_servico/`**: Módulo dedicado às Ordens de Serviço.
- **`app/configuracoes/`**: Painel de configurações gerais do sistema.
- **`app/core/`**: Página principal e dashboard, atuando como o painel central de controle do AluOS.

---

## 🗄️ Modelagem de Banco de Dados (Mapeamento de Entidades)

### 1. Módulo de Clientes e Propostas (`app/clientes/models.py`)

Esse módulo contém as regras de negócios relacionadas às vendas e documentações contratuais.

*   **`Cliente`**: Armazena informações cadastrais básicas do cliente, como nome, apelido, documentos fiscais (CPF/RG), endereço completo e contatos (e-mail, telefones).
*   **`Proposta`**: Vinculada a um `Cliente`. Representa o orçamento ou contrato fechado.
    *   **Status**: `Fechada`, `Em análise`, `Não fechada`.
    *   **Arquivos**: Permite o upload de um arquivo PDF da proposta (`pdf_proposta`).
    *   **Datas Importantes**: Registro das datas de aceite, prazo do material, prazo de instalação e data final.
    *   **Exclusão Inteligente**: O método `delete()` da proposta foi customizado para remover automaticamente do disco físico (diretório `media/`) todos os comprovantes e o PDF associado, evitando arquivos órfãos e economizando espaço no servidor.
*   **`ItemProposta`**: Itens ou serviços contidos em uma proposta (com status `Executado` ou `Pendente`).
*   **`Parcela`**: Armazena a partição financeira da proposta. Possui número de controle, vencimento, status de pagamento (`paga` True/False) e suporte para upload de arquivo físico de comprovante de pagamento.

---

### 2. Módulo de Produtos, Estoque e Auditoria (`app/produtos/models.py`)

Responsável pela gestão de materiais e movimentações físicas no estoque.

*   **`Produto`**: Cadastro completo do item com atributos como fornecedor (fabricante), acabamento, quantidade atual em estoque, preços de custo e de venda.
    *   **Fórmula de Venda**: Permite registrar dinamicamente uma fórmula em formato string (ex: `custo * 2 * 1.25`) para cálculos automáticos de margens de venda.
    *   **Auditoria / Histórico**: O sistema monitora alterações de dados em um produto através do sinal `@receiver(pre_save, sender=Produto)`. Sempre que um valor é editado por um usuário, o histórico gera uma linha no modelo `HistoricoProduto` gravando o valor antigo e o valor novo do atributo alterado.
*   **`PedidoCompra`**: Controle de solicitações de reposição de itens junto aos fornecedores.
*   **`Movimentacao`**: Lançamentos de entrada e saída físicos no estoque.
    *   **Regra de Estoque**: Ao registrar uma movimentação do tipo `entrada`, o estoque (`produto.quantidade`) é incrementado. Caso seja uma `saida`, o estoque é decrementado. O sistema impede saídas se a quantidade em estoque for insuficiente.
    *   **Metadados de Nota Fiscal**: A movimentação armazena dados fiscais detalhados, como número da nota fiscal (NF), fornecedor, data do faturamento e valor.
*   **`HistoricoProduto`**: Registra auditorias automáticas detalhando quem alterou qual campo do produto, a data/hora e a transição do valor.

---

### 3. Módulo de Relatórios de Movimentação (`app/movimentacao/models.py`)

*   **`RelatorioMovimentacao`**: Grava snapshots históricos de movimentações em lote. Os relatórios podem ser configurados em diferentes periodicidades (`diario`, `semanal`, `quinzenal`, `manual`). A saída consolidada é salva em formato `JSONField` diretamente no banco de dados (`dados_json`), otimizando consultas futuras e permitindo rastreabilidade das operações de estoque efetuadas em dados períodos.

---

## ⚡ Fluxos de Trabalho Principais

### A. Autenticação e Segurança
1. O usuário tenta acessar qualquer página interna (como `/dashboard/`).
2. O decorador `@login_required(login_url='auth')` intercepta e redireciona o usuário não autenticado para `/` (tela de login).
3. O login aceita requisições convencionais ou requisições assíncronas assinaladas via cabeçalho `X-Requested-With: XMLHttpRequest` (AJAX). O retorno é enviado em formato JSON, fornecendo uma experiência fluida no frontend.

### B. Gestão de Estoque
1. Uma movimentação de entrada é cadastrada com a quantidade comprada.
2. O banco de dados dispara o gatilho (`save()`) do modelo `Movimentacao`.
3. O estoque atual do `Produto` é acrescido de forma transacional.
4. Caso ocorra uma alteração cadastral no produto (ex: alteração de preço ou descrição), o gatilho `registrar_historico` capta o evento antes de persistir, analisando as diferenças de atributos e gravando o log na tabela `HistoricoProduto`.

---

## 📁 Estrutura de Diretórios do Workspace

*   **`app/`**: Diretório raiz dos pacotes Django da aplicação.
*   **`config/`**: Pasta de configurações globais do projeto (URL routing em `urls.py` e definições do sistema em `settings.py`).
*   **`media/`**: Local de armazenamento físico de arquivos dinâmicos upados por usuários (comprovantes e propostas em PDF).
*   **`static/`**: Arquivos de folha de estilo (CSS), JavaScript global e assets visuais.
*   **`templates/`**: Arquivos HTML estruturados e estendidos via sistema de herança do Django.
