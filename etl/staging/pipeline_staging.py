import pandas as pd

from etl.extract.extrair_dim_produto import (
    extrair_dim_produto
)

from etl.extract.extrair_dim_territorio import (
    extrair_dim_territorio
)

from etl.extract.extrair_fato_venda import (
    extrair_fato_venda
)


# ============================================================
# CONTROLE DE WATERMARK DO STAGING
# ============================================================

def buscar_watermark_staging(
    conexao_postgres,
    processo
):
    """
    Busca a última data carregada do SQL Server
    para a camada de staging.
    """

    sql = """
        SELECT ultima_execucao
        FROM controle.etl_watermark_staging
        WHERE processo = %s
    """

    cursor = conexao_postgres.cursor()

    try:
        cursor.execute(
            sql,
            (processo,)
        )

        resultado = cursor.fetchone()

        if resultado is None:
            return None

        return resultado[0]

    finally:
        cursor.close()


def atualizar_watermark_staging(
    conexao_postgres,
    processo,
    nova_data
):
    """
    Atualiza o watermark do processo de staging.

    Esta função não executa commit isoladamente.
    O commit será realizado junto com a carga dos dados.
    """

    sql = """
        UPDATE controle.etl_watermark_staging
        SET
            ultima_execucao = %s,
            atualizado_em = CURRENT_TIMESTAMP
        WHERE processo = %s
    """

    cursor = conexao_postgres.cursor()

    try:
        cursor.execute(
            sql,
            (
                nova_data,
                processo
            )
        )

    finally:
        cursor.close()


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def valor_ou_none(valor):
    """
    Converte valores NaN/NaT do Pandas para None,
    permitindo o envio correto de NULL ao PostgreSQL.
    """

    if pd.isna(valor):
        return None

    return valor


def data_python(valor):
    """
    Converte Timestamp do Pandas em datetime Python.
    """

    if pd.isna(valor):
        return None

    valor = pd.to_datetime(valor)

    return valor.to_pydatetime()


# ============================================================
# STAGING - PRODUTO
# ============================================================

def carregar_stg_produto(
    conexao_sql_server,
    conexao_postgres
):
    processo = "stg_produto"

    watermark = buscar_watermark_staging(
        conexao_postgres,
        processo
    )

    df = extrair_dim_produto(
        conexao_sql_server,
        watermark
    )

    if df.empty:
        return {
            "processo": processo,
            "extraidos": 0,
            "processados": 0
        }

    sql = """
        INSERT INTO stg.produto (
            product_id,
            nome_produto,
            numero_produto,
            cor,
            tamanho,
            nome_subcategoria,
            nome_categoria,
            preco_lista,
            source_modified_date,
            carregado_em
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s,
            CURRENT_TIMESTAMP
        )

        ON CONFLICT (product_id)
        DO UPDATE SET
            nome_produto = EXCLUDED.nome_produto,
            numero_produto = EXCLUDED.numero_produto,
            cor = EXCLUDED.cor,
            tamanho = EXCLUDED.tamanho,
            nome_subcategoria = EXCLUDED.nome_subcategoria,
            nome_categoria = EXCLUDED.nome_categoria,
            preco_lista = EXCLUDED.preco_lista,
            source_modified_date =
                EXCLUDED.source_modified_date,
            carregado_em = CURRENT_TIMESTAMP
    """

    cursor = conexao_postgres.cursor()

    try:
        for _, linha in df.iterrows():

            cursor.execute(
                sql,
                (
                    int(linha["ProductID"]),
                    valor_ou_none(
                        linha["NomeProduto"]
                    ),
                    valor_ou_none(
                        linha["ProductNumber"]
                    ),
                    valor_ou_none(
                        linha["Color"]
                    ),
                    valor_ou_none(
                        linha["Size"]
                    ),
                    valor_ou_none(
                        linha["NomeSubcategoria"]
                    ),
                    valor_ou_none(
                        linha["NomeCategoria"]
                    ),
                    float(linha["ListPrice"]),
                    data_python(
                        linha["ModifiedDate"]
                    )
                )
            )

        nova_data = pd.to_datetime(
            df["ModifiedDate"],
            errors="coerce"
        ).max()

        if pd.notna(nova_data):
            atualizar_watermark_staging(
                conexao_postgres,
                processo,
                data_python(nova_data)
            )

        conexao_postgres.commit()

    except Exception:
        conexao_postgres.rollback()
        raise

    finally:
        cursor.close()

    return {
        "processo": processo,
        "extraidos": len(df),
        "processados": len(df)
    }


# ============================================================
# STAGING - TERRITÓRIO
# ============================================================

def carregar_stg_territorio(
    conexao_sql_server,
    conexao_postgres
):
    processo = "stg_territorio"

    watermark = buscar_watermark_staging(
        conexao_postgres,
        processo
    )

    df = extrair_dim_territorio(
        conexao_sql_server,
        watermark
    )

    if df.empty:
        return {
            "processo": processo,
            "extraidos": 0,
            "processados": 0
        }

    sql = """
        INSERT INTO stg.territorio (
            territory_id,
            nome_territorio,
            codigo_pais,
            grupo_territorial,
            source_modified_date,
            carregado_em
        )
        VALUES (
            %s, %s, %s, %s, %s,
            CURRENT_TIMESTAMP
        )

        ON CONFLICT (territory_id)
        DO UPDATE SET
            nome_territorio =
                EXCLUDED.nome_territorio,
            codigo_pais =
                EXCLUDED.codigo_pais,
            grupo_territorial =
                EXCLUDED.grupo_territorial,
            source_modified_date =
                EXCLUDED.source_modified_date,
            carregado_em =
                CURRENT_TIMESTAMP
    """

    cursor = conexao_postgres.cursor()

    try:
        for _, linha in df.iterrows():

            cursor.execute(
                sql,
                (
                    int(linha["TerritoryID"]),
                    valor_ou_none(
                        linha["NomeTerritorio"]
                    ),
                    valor_ou_none(
                        linha["CodigoPais"]
                    ),
                    valor_ou_none(
                        linha["GrupoTerritorial"]
                    ),
                    data_python(
                        linha["ModifiedDate"]
                    )
                )
            )

        nova_data = pd.to_datetime(
            df["ModifiedDate"],
            errors="coerce"
        ).max()

        if pd.notna(nova_data):
            atualizar_watermark_staging(
                conexao_postgres,
                processo,
                data_python(nova_data)
            )

        conexao_postgres.commit()

    except Exception:
        conexao_postgres.rollback()
        raise

    finally:
        cursor.close()

    return {
        "processo": processo,
        "extraidos": len(df),
        "processados": len(df)
    }


# ============================================================
# STAGING - VENDA
# ============================================================

def carregar_stg_venda(
    conexao_sql_server,
    conexao_postgres
):
    processo = "stg_venda"

    watermark = buscar_watermark_staging(
        conexao_postgres,
        processo
    )

    df = extrair_fato_venda(
        conexao_sql_server,
        watermark
    )

    if df.empty:
        return {
            "processo": processo,
            "extraidos": 0,
            "processados": 0
        }

    sql = """
        INSERT INTO stg.venda (
            sales_order_id,
            sales_order_detail_id,
            order_date,
            product_id,
            territory_id,
            quantidade,
            preco_unitario,
            percentual_desconto_item,
            line_total,
            custo_unitario,
            origem_custo,
            source_modified_date,
            carregado_em
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s,
            CURRENT_TIMESTAMP
        )

        ON CONFLICT (
            sales_order_id,
            sales_order_detail_id
        )
        DO UPDATE SET
            order_date =
                EXCLUDED.order_date,
            product_id =
                EXCLUDED.product_id,
            territory_id =
                EXCLUDED.territory_id,
            quantidade =
                EXCLUDED.quantidade,
            preco_unitario =
                EXCLUDED.preco_unitario,
            percentual_desconto_item =
                EXCLUDED.percentual_desconto_item,
            line_total =
                EXCLUDED.line_total,
            custo_unitario =
                EXCLUDED.custo_unitario,
            origem_custo =
                EXCLUDED.origem_custo,
            source_modified_date =
                EXCLUDED.source_modified_date,
            carregado_em =
                CURRENT_TIMESTAMP
    """

    cursor = conexao_postgres.cursor()

    try:
        for _, linha in df.iterrows():

            territory_id = valor_ou_none(
                linha["TerritoryID"]
            )

            custo_unitario = valor_ou_none(
                linha["CustoUnitarioAplicado"]
            )

            cursor.execute(
                sql,
                (
                    int(linha["SalesOrderID"]),
                    int(
                        linha[
                            "SalesOrderDetailID"
                        ]
                    ),
                    data_python(
                        linha["OrderDate"]
                    ),
                    int(linha["ProductID"]),
                    (
                        None
                        if territory_id is None
                        else int(territory_id)
                    ),
                    int(linha["OrderQty"]),
                    float(linha["UnitPrice"]),
                    float(
                        linha[
                            "UnitPriceDiscount"
                        ]
                    ),
                    float(linha["ValorReceita"]),
                    (
                        None
                        if custo_unitario is None
                        else float(
                            custo_unitario
                        )
                    ),
                    valor_ou_none(
                        linha["OrigemCusto"]
                    ),
                    data_python(
                        linha["ModifiedDate"]
                    )
                )
            )

        nova_data = pd.to_datetime(
            df["ModifiedDate"],
            errors="coerce"
        ).max()

        if pd.notna(nova_data):
            atualizar_watermark_staging(
                conexao_postgres,
                processo,
                data_python(nova_data)
            )

        conexao_postgres.commit()

    except Exception:
        conexao_postgres.rollback()
        raise

    finally:
        cursor.close()

    return {
        "processo": processo,
        "extraidos": len(df),
        "processados": len(df)
    }


# ============================================================
# PIPELINE COMPLETO DO STAGING
# ============================================================

def executar_pipeline_staging(
    conexao_sql_server,
    conexao_postgres
):
    """
    Executa a carga incremental completa do staging.
    """

    resultados = []

    resultados.append(
        carregar_stg_produto(
            conexao_sql_server,
            conexao_postgres
        )
    )

    resultados.append(
        carregar_stg_territorio(
            conexao_sql_server,
            conexao_postgres
        )
    )

    resultados.append(
        carregar_stg_venda(
            conexao_sql_server,
            conexao_postgres
        )
    )

    return resultados