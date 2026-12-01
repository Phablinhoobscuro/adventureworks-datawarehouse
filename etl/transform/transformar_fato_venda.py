import pandas as pd


def transformar_fato_venda(
    df_vendas,
    df_produto,
    df_territorio
):

    df = df_vendas.copy()

    df_produto = df_produto.copy()
    df_territorio = df_territorio.copy()


    df = df.rename(columns={
        "SalesOrderID": "sales_order_id",
        "SalesOrderDetailID": "sales_order_detail_id",
        "OrderQty": "quantidade",
        "UnitPrice": "preco_unitario",
        "UnitPriceDiscount": "percentual_desconto_item",
        "ValorReceita": "valor_receita",
        "ValorBrutoItem": "valor_bruto_item",
        "ValorDesconto": "valor_desconto",
        "CustoUnitarioAplicado": "custo_unitario_aplicado",
        "OrigemCusto": "origem_custo",
        "CustoTotal": "custo_total",
        "ModifiedDate": "modified_date"
    })


    df["OrderDate"] = pd.to_datetime(
        df["OrderDate"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["OrderDate"]
    )

    df["sk_tempo"] = (
        df["OrderDate"]
        .dt.strftime("%Y%m%d")
        .astype(int)
    )

  

    df["ProductID"] = pd.to_numeric(
        df["ProductID"],
        errors="coerce"
    ).astype("Int64")

    df["TerritoryID"] = pd.to_numeric(
        df["TerritoryID"],
        errors="coerce"
    ).astype("Int64")

    df_produto["product_id_oltp"] = pd.to_numeric(
        df_produto["product_id_oltp"],
        errors="coerce"
    ).astype("Int64")

    df_territorio["territory_id_oltp"] = pd.to_numeric(
        df_territorio["territory_id_oltp"],
        errors="coerce"
    ).astype("Int64")

 

    df = df.merge(
        df_produto[
            [
                "sk_produto",
                "product_id_oltp"
            ]
        ],
        left_on="ProductID",
        right_on="product_id_oltp",
        how="left"
    )

   
    df["sk_produto"] = (
        df["sk_produto"]
        .fillna(-1)
        .astype(int)
    )



    df = df.merge(
        df_territorio[
            [
                "sk_territorio",
                "territory_id_oltp"
            ]
        ],
        left_on="TerritoryID",
        right_on="territory_id_oltp",
        how="left"
    )

    df["sk_territorio"] = (
        df["sk_territorio"]
        .fillna(-1)
        .astype(int)
    )



    colunas_inteiras = [
        "sales_order_id",
        "sales_order_detail_id",
        "quantidade"
    ]

    for coluna in colunas_inteiras:
        df[coluna] = pd.to_numeric(
            df[coluna],
            errors="coerce"
        )

    df = df.dropna(
        subset=colunas_inteiras
    )

    for coluna in colunas_inteiras:
        df[coluna] = (
            df[coluna]
            .astype(int)
        )


    colunas_numericas = [
        "preco_unitario",
        "percentual_desconto_item",
        "valor_receita",
        "valor_bruto_item",
        "valor_desconto",
        "custo_unitario_aplicado",
        "custo_total"
    ]

    for coluna in colunas_numericas:
        df[coluna] = pd.to_numeric(
            df[coluna],
            errors="coerce"
        )

   
    df["origem_custo"] = (
        df["origem_custo"]
        .fillna("FALLBACK_ATUAL")
    )


    df["margem_bruta"] = (
        df["valor_receita"]
        - df["custo_total"]
    )


    df["modified_date"] = pd.to_datetime(
        df["modified_date"],
        errors="coerce"
    )


    df = df.drop_duplicates(
        subset=[
            "sales_order_id",
            "sales_order_detail_id"
        ],
        keep="last"
    )

    return df[
        [
            "sales_order_id",
            "sales_order_detail_id",
            "sk_tempo",
            "sk_produto",
            "sk_territorio",
            "quantidade",
            "preco_unitario",
            "percentual_desconto_item",
            "valor_receita",
            "valor_bruto_item",
            "valor_desconto",
            "custo_unitario_aplicado",
            "origem_custo",
            "custo_total",
            "margem_bruta",
            "modified_date"
        ]
    ]