-- Star Schema da Controladoria PNCP.
-- O banco pncp_controladoria deve existir antes da execução deste DDL.
-- O script é idempotente e cria dimensões antes da tabela fato.

CREATE TABLE IF NOT EXISTS dim_orgao (
    sk_orgao INTEGER PRIMARY KEY,
    cnpj_orgao VARCHAR(14) NOT NULL UNIQUE,
    nome_orgao TEXT,
    poder VARCHAR(20) NOT NULL,
    CONSTRAINT ck_dim_orgao_sk CHECK (sk_orgao = -1 OR sk_orgao > 0),
    CONSTRAINT ck_dim_orgao_cnpj CHECK (
        cnpj_orgao = 'NAO-INFORMADO' OR cnpj_orgao ~ '^[0-9]{14}$'
    ),
    CONSTRAINT ck_dim_orgao_poder CHECK (
        poder IN ('Executivo', 'Legislativo', 'Judiciário', 'Não informado')
    )
);

CREATE TABLE IF NOT EXISTS dim_fornecedor (
    sk_fornecedor INTEGER PRIMARY KEY,
    ni_fornecedor VARCHAR(32) NOT NULL UNIQUE,
    nome_fornecedor TEXT,
    tipo_pessoa VARCHAR(20) NOT NULL,
    porte TEXT,
    CONSTRAINT ck_dim_fornecedor_sk CHECK (sk_fornecedor = -1 OR sk_fornecedor > 0)
);

CREATE TABLE IF NOT EXISTS dim_modalidade (
    sk_modalidade INTEGER PRIMARY KEY,
    modalidade_id SMALLINT NOT NULL UNIQUE,
    nome_modalidade VARCHAR(60) NOT NULL,
    CONSTRAINT ck_dim_modalidade_sk CHECK (sk_modalidade = -1 OR sk_modalidade > 0),
    CONSTRAINT ck_dim_modalidade_id CHECK (
        modalidade_id = -1 OR modalidade_id IN (4, 5, 6, 7, 8, 9, 12)
    )
);

CREATE TABLE IF NOT EXISTS dim_localidade (
    sk_localidade INTEGER PRIMARY KEY,
    uf_sigla VARCHAR(2) NOT NULL UNIQUE,
    uf_nome VARCHAR(60) NOT NULL,
    regiao VARCHAR(30) NOT NULL,
    CONSTRAINT ck_dim_localidade_sk CHECK (sk_localidade = -1 OR sk_localidade > 0),
    CONSTRAINT ck_dim_localidade_uf CHECK (uf_sigla = '??' OR uf_sigla ~ '^[A-Z]{2}$')
);

CREATE TABLE IF NOT EXISTS fato_item_contratado (
    sk_fato BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero_controle_pncp VARCHAR(60) NOT NULL,
    numero_item INTEGER NOT NULL,
    sk_orgao INTEGER NOT NULL,
    sk_fornecedor INTEGER NOT NULL,
    sk_modalidade INTEGER NOT NULL,
    sk_localidade INTEGER NOT NULL,
    data_publicacao DATE NOT NULL,
    data_homologacao DATE,
    descricao_item TEXT,
    perfil_gasto VARCHAR(30) NOT NULL,
    quantidade NUMERIC(18,4) NOT NULL,
    valor_unitario_estimado NUMERIC(18,4) NOT NULL,
    valor_total_estimado NUMERIC(18,2) NOT NULL,
    valor_unitario_homologado NUMERIC(18,4) NOT NULL,
    valor_total_homologado NUMERIC(18,2) NOT NULL,
    comparavel SMALLINT NOT NULL,
    economia_valor NUMERIC(18,2),
    dias_ciclo INTEGER,
    CONSTRAINT uq_fato_compra_item UNIQUE (numero_controle_pncp, numero_item),
    CONSTRAINT fk_fato_orgao FOREIGN KEY (sk_orgao) REFERENCES dim_orgao (sk_orgao),
    CONSTRAINT fk_fato_fornecedor FOREIGN KEY (sk_fornecedor) REFERENCES dim_fornecedor (sk_fornecedor),
    CONSTRAINT fk_fato_modalidade FOREIGN KEY (sk_modalidade) REFERENCES dim_modalidade (sk_modalidade),
    CONSTRAINT fk_fato_localidade FOREIGN KEY (sk_localidade) REFERENCES dim_localidade (sk_localidade),
    CONSTRAINT ck_fato_numero_item CHECK (numero_item > 0),
    CONSTRAINT ck_fato_quantidade CHECK (quantidade > 0),
    CONSTRAINT ck_fato_valor_unitario_estimado CHECK (valor_unitario_estimado > 0),
    CONSTRAINT ck_fato_total_estimado CHECK (valor_total_estimado >= 1),
    CONSTRAINT ck_fato_valor_unitario_homologado CHECK (valor_unitario_homologado > 0),
    -- A regra do projeto mantém três totais homologados que arredondam para R$ 0,00.
    CONSTRAINT ck_fato_total_homologado CHECK (valor_total_homologado >= 0),
    CONSTRAINT ck_fato_comparavel CHECK (comparavel IN (0, 1)),
    CONSTRAINT ck_fato_economia CHECK (
        (comparavel = 1 AND economia_valor IS NOT NULL)
        OR (comparavel = 0 AND economia_valor IS NULL)
    ),
    CONSTRAINT ck_fato_ciclo CHECK (dias_ciclo IS NULL OR dias_ciclo >= 0),
    CONSTRAINT ck_fato_cronologia CHECK (
        data_homologacao IS NULL OR data_homologacao >= data_publicacao
    ),
    CONSTRAINT ck_fato_perfil CHECK (
        perfil_gasto IN ('Bens', 'Serviços', 'Obras e engenharia')
    )
);

CREATE INDEX IF NOT EXISTS ix_fato_sk_orgao ON fato_item_contratado (sk_orgao);
CREATE INDEX IF NOT EXISTS ix_fato_sk_fornecedor ON fato_item_contratado (sk_fornecedor);
CREATE INDEX IF NOT EXISTS ix_fato_sk_modalidade ON fato_item_contratado (sk_modalidade);
CREATE INDEX IF NOT EXISTS ix_fato_sk_localidade ON fato_item_contratado (sk_localidade);
CREATE INDEX IF NOT EXISTS ix_fato_data_publicacao ON fato_item_contratado (data_publicacao);
