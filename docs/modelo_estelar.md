# Modelo dimensional — Star Schema

A camada Gold forma um Star Schema com `fato_item_contratado` no centro e quatro dimensões ligadas por chaves substitutas. O grão da fato é um item válido por contratação, único em `(numero_controle_pncp, numero_item)`. `sk_fato` é gerada pelo PostgreSQL como `IDENTITY`; as SKs das dimensões são geradas em Python.

```mermaid
erDiagram
    dim_orgao ||--o{ fato_item_contratado : sk_orgao
    dim_fornecedor ||--o{ fato_item_contratado : sk_fornecedor
    dim_modalidade ||--o{ fato_item_contratado : sk_modalidade
    dim_localidade ||--o{ fato_item_contratado : sk_localidade

    dim_orgao {
        int sk_orgao PK
        varchar cnpj_orgao UK
        text nome_orgao
        varchar poder
    }
    dim_fornecedor {
        int sk_fornecedor PK
        varchar ni_fornecedor UK
        text nome_fornecedor
        varchar tipo_pessoa
        text porte
    }
    dim_modalidade {
        int sk_modalidade PK
        smallint modalidade_id UK
        varchar nome_modalidade
    }
    dim_localidade {
        int sk_localidade PK
        varchar uf_sigla UK
        varchar uf_nome
        varchar regiao
    }
    fato_item_contratado {
        bigint sk_fato PK
        varchar numero_controle_pncp UK
        int numero_item UK
        int sk_orgao FK
        int sk_fornecedor FK
        int sk_modalidade FK
        int sk_localidade FK
        date data_publicacao
        date data_homologacao
        numeric quantidade
        numeric valor_total_estimado
        numeric valor_total_homologado
        smallint comparavel
        numeric economia_valor
        int dias_ciclo
    }
```

As quatro dimensões são carregadas antes da fato. Para chaves ausentes, cada dimensão recebe uma linha `Não informado` com SK `-1`, validada para não colidir com uma chave natural. Os totais homologados arredondados a zero são permitidos (`>= 0`); preços unitários, quantidade e total estimado precisam ser positivos. Economia pode ser negativa ou nula, conforme comparabilidade.
