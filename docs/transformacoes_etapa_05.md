# Transformações e regras de negócio — Etapa 5

`notebooks/05_bronze_para_silver.ipynb` e `notebooks/06_silver_para_gold.ipynb` executam as camadas separadamente, usando funções de `src/montar_tabelas.py`. A camada Bronze usa os CSVs originais em `data/raw/`, lidos como texto e nunca alterados. Silver fica em `data/processed/silver/`; Gold fica em `data/processed/gold/`. As duas camadas geradas são ignoradas pelo Git.

## Ordem aplicada

1. Limpa documentos, textos, identificadores, números e datas; deriva modalidade, poder e região.
2. Marca cancelamento pela presença de `data_cancelamento` e descarta esses resultados antes da classificação.
3. Preenche `ordem_classificacao_srp` ausente com 1; ordena por ordem e sequencial numérico; mantém um resultado por chave compra + item.
4. Faz junção interna: os 852 itens sem resultado elegível não entram na fato e não são rejeições.
5. Usa quantidade homologada se diferente de zero; caso contrário, quantidade do item. Calcula ambos os totais com essa quantidade e os preços unitários. Os totais brutos são descartados antes da junção.
6. Aplica as regras de rejeição e conta cada item uma vez, pelo primeiro motivo. Só os válidos seguem para a fato.
7. Marca comparabilidade, calcula economia apenas para comparáveis e mantém valores negativos.
8. Anula data de homologação anterior à publicação e calcula ciclo em dias para os casos com as duas datas válidas.
9. Classifica obras/engenharia antes de serviços e bens. A busca usa palavras completas na descrição do item e no objeto da compra; `categoria_item` não participa.
10. Monta dimensões de órgão, fornecedor, modalidade e localidade, com SKs. Quando falta correspondência, inclui a linha `Não informado` com SK -1 após verificar colisão da chave reservada.

## Primeiro motivo de rejeição

A contagem é mutuamente exclusiva: um item que viola várias regras aparece apenas no primeiro motivo, seguindo a ordem da lista no script.

| Primeiro motivo | Itens |
|---|---:|
| Quantidade inválida | 1 |
| Estimado unitário inválido | 23 |
| Homologado unitário inválido | 6 |
| Orçamento sigiloso | 0 |
| Estimado abaixo de R$ 1 | 59 |
| Homologado acima de 1.000 vezes o estimado | 7 |
| Total acima de R$ 1 trilhão | 3 |
| **Total rejeitado** | **99** |

A execução também grava essas contagens em `data/processed/gold/resumo_rejeicoes.csv`.

## Conferência observada

| Indicador | Resultado |
|---|---:|
| Itens com resultado elegível antes das rejeições | 6.225 |
| Itens válidos na fato | 6.126 |
| Chaves compra + item duplicadas na fato | 0 |
| Contratações distintas | 1.962 |
| Fornecedores / órgãos / modalidades / UFs | 2.652 / 363 / 7 / 27 |
| Itens comparáveis / não comparáveis | 5.457 / 669 |
| Volume homologado de todos os itens válidos | R$ 8.044.498.805,74 |
| Estimado total de todos os itens válidos | R$ 32.629.639.732,13 |
| Estimado comparável | R$ 6.867.663.469,91 |
| Economia nominal / percentual comparável | R$ 992.861.686,95 / 14,46% |
| Comparáveis com homologado maior que estimado | 27 |
| Ciclos válidos / sem ciclo | 5.896 / 230 |
| Ciclo médio / máximo | 48,1 / 611 dias |

| Perfil | Itens | Participação no volume homologado |
|---|---:|---:|
| Obras e engenharia | 967 | 60,8% |
| Serviços | 1.849 | 36,6% |
| Bens | 3.310 | 2,6% |

Para repetir a limpeza, execute `python -m src.limpeza`. Para o fluxo principal, rode os notebooks Silver e Gold na ordem indicada. `python -m src.montar_tabelas` continua disponível como atalho de execução das duas etapas; as saídas são regeneráveis.
