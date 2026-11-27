-- ============================================================
-- CAMADA DE STAGING - ADVENTUREWORKS
-- Dados intermediários entre o OLTP SQL Server e o DW
-- ============================================================

BEGIN;

CREATE SCHEMA IF NOT EXISTS stg;

CREATE SCHEMA IF NOT EXISTS controle;


-- ============================================================
-- STAGING - PRODUTO
-- ============================================================

CREATE TABLE IF NOT EXISTS stg.produto (
    product_id              INTEGER PRIMARY KEY,
    nome_produto            VARCHAR(100),
    numero_produto          VARCHAR(25),
    cor                     VARCHAR(15),
    tamanho                 VARCHAR(10),
    nome_subcategoria       VARCHAR(50),
    nome_categoria          VARCHAR(50),
    preco_lista             NUMERIC(19,4),

    source_modified_date    TIMESTAMP NOT NULL,

    carregado_em            TIMESTAMPTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- STAGING - TERRITÓRIO
-- ============================================================

CREATE TABLE IF NOT EXISTS stg.territorio (
    territory_id            INTEGER PRIMARY KEY,
    nome_territorio         VARCHAR(50),
    codigo_pais             VARCHAR(3),
    grupo_territorial       VARCHAR(50),

    source_modified_date    TIMESTAMP NOT NULL,

    carregado_em            TIMESTAMPTZ NOT NULL
                            DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- STAGING - VENDAS
--
-- Grão:
-- 1 registro = 1 item de pedido de venda
-- ============================================================

CREATE TABLE IF NOT EXISTS stg.venda (
    sales_order_id              INTEGER NOT NULL,
    sales_order_detail_id       INTEGER NOT NULL,

    order_date                  TIMESTAMP NOT NULL,

    product_id                  INTEGER,
    territory_id                INTEGER,

    quantidade                  INTEGER,
    preco_unitario              NUMERIC(19,4),
    percentual_desconto_item    NUMERIC(9,6),

    line_total                  NUMERIC(20,6),

    custo_unitario              NUMERIC(19,4),
    origem_custo                VARCHAR(20),

    source_modified_date        TIMESTAMP NOT NULL,

    carregado_em                TIMESTAMPTZ NOT NULL
                                DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_stg_venda
        PRIMARY KEY (
            sales_order_id,
            sales_order_detail_id
        )
);


-- ============================================================
-- ÍNDICES PARA CONTROLE INCREMENTAL
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_stg_produto_modified
    ON stg.produto (source_modified_date);

CREATE INDEX IF NOT EXISTS idx_stg_territorio_modified
    ON stg.territorio (source_modified_date);

CREATE INDEX IF NOT EXISTS idx_stg_venda_modified
    ON stg.venda (source_modified_date);


-- ============================================================
-- WATERMARK DA CAMADA DE STAGING
--
-- Este controle é separado do watermark do DW.
-- Assim podemos saber:
--
-- SQL Server -> Staging
-- Staging    -> DW
--
-- independentemente.
-- ============================================================

CREATE TABLE IF NOT EXISTS controle.etl_watermark_staging (
    processo            VARCHAR(100) PRIMARY KEY,
    ultima_execucao     TIMESTAMP NULL,

    atualizado_em       TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP
);


INSERT INTO controle.etl_watermark_staging (
    processo,
    ultima_execucao
)
VALUES
    ('stg_produto', NULL),
    ('stg_territorio', NULL),
    ('stg_venda', NULL)

ON CONFLICT (processo)
DO NOTHING;


-- ============================================================
-- DOCUMENTAÇÃO
-- ============================================================

COMMENT ON SCHEMA stg IS
'Área intermediária de staging do AdventureWorks2016 antes da carga dimensional.';

COMMENT ON TABLE stg.produto IS
'Produtos extraídos do SQL Server antes da transformação dimensional.';

COMMENT ON TABLE stg.territorio IS
'Territórios extraídos do SQL Server antes da transformação dimensional.';

COMMENT ON TABLE stg.venda IS
'Itens de pedidos extraídos do SQL Server antes da transformação e carga da fato_venda.';


COMMIT;