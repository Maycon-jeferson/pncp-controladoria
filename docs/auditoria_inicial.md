# Auditoria inicial dos dados brutos

Os três arquivos de `data/raw/` foram lidos com Pandas usando `dtype=str` e `keep_default_na=False`, para manter os identificadores como texto e observar os nulos originais sem conversão automática. A auditoria não alterou os CSVs. Nenhum documento pessoal é reproduzido neste relatório.

## Estrutura e volume

| Arquivo | Linhas | Colunas |
|---|---:|---:|
| `compras.csv` | 2.042 | 25 |
| `itens.csv` | 7.077 | 14 |
| `resultados.csv` | 15.896 | 13 |

Os cabeçalhos correspondem ao dicionário do kit: compras contém identificadores da contratação, órgão, localização, modalidade, valores e datas; itens contém a chave composta, descrição, quantidade, valores e sinalizador de sigilo; resultados contém a chave composta, classificação, fornecedor, valores e datas de resultado/cancelamento.

## Ausências e nulos disfarçados

| Arquivo/campo | Ocorrências observadas |
|---|---:|
| compras: `data_abertura_proposta` vazia | 617 |
| compras: `data_encerramento_proposta` vazia | 617 |
| itens: `unidade_medida` vazia | 9 |
| itens: `catalogo_codigo_item` vazio | 7.068 |
| resultados: `ordem_classificacao_srp` vazia | 11.976 |
| resultados: `data_cancelamento` vazia | 15.834 |
| resultados: `data_cancelamento` preenchida | 62 |

Também há tokens textuais que representam ausência. Os mais recorrentes são `NÃO SE APLICA` em `itens.categoria_item` (7.077), `resultados.porte` (4.836 somando os tokens observados) e `itens.criterio_julgamento` (1.883). Há ocorrências de `N/A`, `NULL`, hífen, `SEM INFORMAÇÃO` e `NÃO INFORMADO` em `compras.processo`, `compras.modo_disputa`, `itens.situacao_item` e `resultados.porte`.

O valor textual literal `0` aparece em `compras.processo` (12), `compras.modo_disputa` (7), `itens.situacao_item` (25) e `resultados.porte` (57). Na limpeza de texto será tratado como ausência. Zeros em campos numéricos serão preservados como valores e avaliados pelas regras de negócio.

## Chaves e relacionamentos

- `compras.numero_controle_pncp`: nenhuma chave repetida.
- `itens.(numero_controle_pncp, numero_item)`: nenhuma chave repetida.
- `resultados.(numero_controle_pncp, numero_item, sequencial_resultado)`: nenhuma chave repetida.
- Não há itens sem compra correspondente nem resultados sem item correspondente.
- 852 itens não têm nenhuma linha em `resultados`; serão distinguidos de itens com resultado elegível conforme a regra de seleção.

## Identificadores

Os identificadores vêm com e sem máscara e alguns perderam zeros à esquerda. Após remover caracteres de máscara, 1.965 dos 2.042 CNPJs de órgão têm 14 dígitos; 77 têm menos de 14. Nos resultados, por tipo informado, 11.150 registros PJ têm 14 dígitos e 194 têm comprimento menor; 4.372 registros PF têm 11 dígitos e 159 têm comprimento menor. Os 21 documentos PE têm comprimentos variados.

Decisão: remover máscaras e recuperar zeros somente quando o tipo e o comprimento padrão do documento permitirem. Não completar documentos PE nem inventar dígitos para casos ambíguos. Preservar os campos originais durante o ETL para rastreabilidade.

## Valores e datas

Os campos numéricos são texto e misturam números com ponto decimal e formatos com vírgula decimal/ponto de milhar; há também valores com `R$` e separadores no padrão ponto decimal/vírgula de milhar. Não foram encontrados campos numéricos vazios, valores negativos, parênteses para negativos ou valores que não pudessem ser interpretados pelas formas observadas. Foram encontrados zeros numéricos, portanto eles não serão tratados como nulos. Os totais informados nos CSVs não serão usados para calcular os totais da fato: a regra do projeto usa preço unitário multiplicado pela quantidade definida para cada item.

As datas aparecem em formatos com barras, hífens, pontos, `YYYYMMDD` e timestamps ISO. Todas as datas não vazias foram interpretáveis na auditoria. As 2.042 datas de publicação válidas cobrem 02/01/2025 a 31/12/2025. Em 3.245 linhas brutas de resultados, `data_resultado` antecede a publicação da compra associada; isso será reavaliado após descartar cancelados e selecionar o resultado elegível. Na fato, a data de homologação anterior à publicação será anulada e não produzirá ciclo.

## Codificação e textos

Os três CSVs decodificam estritamente como UTF-8, sem caractere de substituição. Ainda assim, foram identificadas sequências típicas de mojibake em descrições/objetos: 47 linhas de `compras.objeto_compra`, 130 de `itens.descricao` e 1 de `resultados.nome_fornecedor`. O restante também pode conter diferenças de caixa, espaços repetidos e caracteres invisíveis.

Decisão: remover caracteres invisíveis, normalizar espaços e caixa nos campos definidos pelo modelo e aplicar a correção conservadora de mojibake do kit. Os valores brutos permanecerão preservados.

## Aplicação nas próximas etapas

- Leitura inicial sempre como texto, sem conversão automática de identificadores.
- Limpar tokens nulos nos campos textuais; não converter zero numérico em nulo.
- Normalizar documentos, números e datas com funções específicas, mantendo os CSVs originais intactos.
- Selecionar resultados somente depois de excluir os cancelados; usar ordem ausente como 1 e sequencial numérico como desempate.
- Aplicar a regra cronológica à linha de resultado selecionada e verificar chaves/relacionamentos na montagem da fato.
