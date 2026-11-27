import pandas as pd


# ============================================================
# PRODUTO
# ============================================================

def extrair_stg_produto(
    conexao_postgres,
    data_controle=None
):
    """
    Extrai produtos da camada de staging.

    Os aliases mantêm o mesmo formato esperado pelas
    transformações já existentes do projeto.
    """

    sql = """
        SELECT
            product_id AS "ProductID",
            nome_produto AS "NomeProduto",
            numero_produto AS "ProductNumber",
            cor AS "Color",
            tamanho AS "Size",
            nome_subcategoria AS "NomeSubcategoria",
            nome_categoria AS "NomeCategoria",
            preco_lista AS "ListPrice",
            source_modified_date AS "ModifiedDate"
        FROM stg.produto
    """

    parametros = None

    if data_controle is not None:
        sql += """
            WHERE source_modified_date > %s
        """

        parametros = (data_controle,)

    return pd.read_sql(
        sql,
        conexao_postgres,
        params=parametros
    )


# ============================================================
# TERRITÓRIO
# ============================================================

def extrair_stg_territorio(
    conexao_postgres,
    data_controle=None
):
    """
    Extrai territórios da camada de staging.
    """

    sql = """
        SELECT
            territory_id AS "TerritoryID",
            nome_territorio AS "NomeTerritorio",
            codigo_pais AS "CodigoPais",
            grupo_territorial AS "GrupoTerritorial",
            source_modified_date AS "ModifiedDate"
        FROM stg.territorio
    """

    parametros = None

    if data_controle is not None:
        sql += """
            WHERE source_modified_date > %s
        """

        parametros = (data_controle,)

    return pd.read_sql(
        sql,
        conexao_postgres,
        params=parametros
    )


# ============================================================
# TEMPO
# ============================================================

def extrair_stg_tempo(conexao_postgres):
    """
    Gera a dimensão tempo usando o intervalo de datas
    existente em stg.venda.
    """

    sql = """
        SELECT
            MIN(order_date) AS "DataInicial",
            MAX(order_date) AS "DataFinal"
        FROM stg.venda
    """

    df_periodo = pd.read_sql(
        sql,
        conexao_postgres
    )

    data_inicial = pd.to_datetime(
        df_periodo["DataInicial"].iloc[0]
    )

    data_final = pd.to_datetime(
        df_periodo["DataFinal"].iloc[0]
    )

    datas = pd.date_range(
        start=data_inicial,
        end=data_final,
        freq="D"
    )

    df = pd.DataFrame({
        "DataCompleta": datas
    })

    df["TempoKey"] = (
        df["DataCompleta"]
        .dt.strftime("%Y%m%d")
        .astype(int)
    )

    df["Dia"] = df["DataCompleta"].dt.day
    df["Mes"] = df["DataCompleta"].dt.month
    df["NomeMes"] = df["DataCompleta"].dt.month_name()
    df["Trimestre"] = df["DataCompleta"].dt.quarter
    df["Ano"] = df["DataCompleta"].dt.year

    df["DiaSemana"] = (
        df["DataCompleta"].dt.dayofweek + 1
    )

    df["NomeDiaSemana"] = (
        df["DataCompleta"].dt.day_name()
    )

    df["SemanaAno"] = (
        df["DataCompleta"]
        .dt.isocalendar()
        .week
        .astype(int)
    )

    df["FimDeSemana"] = (
        df["DataCompleta"]
        .dt.dayofweek
        .isin([5, 6])
    )

    return df


# ============================================================
# FATO VENDA
# ============================================================

def extrair_stg_fato_venda(
    conexao_postgres,
    data_controle=None
):
    """
    Extrai vendas do staging no formato esperado pela
    transformação da tabela fato.

    Alguns campos derivados são reconstruídos a partir
    dos dados brutos armazenados no staging.
    """

    sql = """
        SELECT
            order_date AS "OrderDate",

            product_id AS "ProductID",
            territory_id AS "TerritoryID",

            sales_order_id AS "SalesOrderID",
            sales_order_detail_id AS "SalesOrderDetailID",

            quantidade AS "OrderQty",
            preco_unitario AS "UnitPrice",
            percentual_desconto_item AS "UnitPriceDiscount",

            quantidade * preco_unitario
                AS "ValorBrutoItem",

            quantidade
                * preco_unitario
                * percentual_desconto_item
                AS "ValorDesconto",

            line_total AS "ValorReceita",

            custo_unitario
                AS "CustoUnitarioAplicado",

            origem_custo
                AS "OrigemCusto",

            quantidade * custo_unitario
                AS "CustoTotal",

            source_modified_date
                AS "ModifiedDate"

        FROM stg.venda
    """

    parametros = None

    if data_controle is not None:
        sql += """
            WHERE source_modified_date > %s
        """

        parametros = (data_controle,)

    return pd.read_sql(
        sql,
        conexao_postgres,
        params=parametros
    )