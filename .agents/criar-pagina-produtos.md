# CRIAÇÃO DA SESSÃO DE PRODUTOS

## MODELO BASE
![alt text](image.png)
- utilize o modelo para fazer a página
- crie funções baseadas no modelo
- cada produto precisa ter: id ebbel, id fabricante, localização no estoque, fabricante, linha do fabricante, descrição, acabamento, tamanho, unidade, quantidade, preço de custo, preço de venda, grupo, sub-grupo

# REGRA IMPORTANTE PARA A CRIAÇÃO DE PÁGINA DE PRODUTOS:
- NÃO USE O INPUT POOL ONDE O USUÁRIO VAI DIGITAR O VALOR DO PRODUTO, POIS ELE TRAVA, USE SEMPRE O SELECT POOL
- a criação da página de produtos NÃO PODE SEGUIR o design da imagem em anexo, ela serve apenas para como modelo lógico, não visual
- o design precisa seguir o que já está em ativo (clientes, dashboard...)
- o sistema deve ser todo em Português-BR

## TELA
- Crie uma área para exibir uma lista com todos os produtos cadastrados
- ao clicar em adicionar novo produto, deve abrir um modal para adicionar novos produtos
- ao clicar no produto na tabela deve abrir informações dele e uma opção para editá-lo

### TABELA
- id ebbel
- id fabricante
- localização
- fabricante
- linha do fabricante
- descrição
- acabamento
- tamanho
- unidade
- quantidade
- preço de custo
- preço de venda
- grupo
- sub-grupo

### EXPLICAÇÃO DOS CAMPOS
- id ebbel: pode ser um número de 1 ao infinito, é o cadastro interno da empresa
- id fabricante: código do produto q o fabricante fornece. Ex.: LG152, VL001, VL024
- localização: Ex.: A01G01, A03G02
- Linha: Produtiva 25, Master, Linha 32..
- Descrição: Perfil VL024 Coluna 94mm
- Acabamento: Preto, Branco, Fosco, Natural
- Unidade: PCT, BAR, KIT
- Quantidade: ...
- Preço de Custo: R$ 100,00
- Preço de Venda: R$ 100,00 x 2 x 1,25
- Grupo: Esquadrias, Pele de Vidro, ACM, Guarda Corpo
- SubGrupo: 
    - Se Esquadrias: Portas, Janelas, Maxim Ar
    - Se Pele de Vidro: Estrutura, Quadro
    - Guarda Corpo: Montante, Autoportante, Torre Inox, Infinito

### CAMPOS COM PREENCHIMENTO OBRIGATÓRIOS
- id ebbel
- fabricante
- descrição
- acabamento
- unidade
- quantidade
- preço de custo
- preço de venda

### CONFIGURAÇÕES EXTRAS
- Preço de venda pode ter cálculo customizável em cada produto:
  - Ex.: VALOR PRODUTO X 2 X 1,25 || VALOR PRODUTO X 2 X 1,35 || VALOR PRODUTO X (CUSTOMIZAÇÃO DE MULTIPLICADOR)
  - o campo de preço de venda pode ter opção padrão de VALOR PRODUTO X 2 X 1,25 (eu altero apenas o preço de venda se o usuário quiser)
