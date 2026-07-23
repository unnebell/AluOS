# Regras do Projeto - AluOS

## Componentes de Interface de Usuário (UI)

### Evitar `<select>` Nativo (Dropdowns)
* **Regra**: Nunca utilize o elemento HTML `<select>` nativo para seleções e filtros importantes em formulários e tabelas.
* **Justificativa**: Os seletores nativos renderizam de forma inconsistente entre sistemas operacionais e navegadores (gerando dropdowns quadrados, azuis e sem controle estético refinado).
* **Solução**: Sempre utilize o modelo de design **Custom Dropdown** implementado no projeto (uma estrutura composta por um trigger com classe `.dropdown-trigger` contendo uma seta chevron, um menu flutuante `.dropdown-menu` posicionado de forma absoluta com cantos arredondados, sombras e rolagem interna, e itens de lista `.dropdown-item` com hover e marcação de selecionado).
