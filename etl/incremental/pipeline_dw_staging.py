import pandas as pd

from etl.control.watermark import (
    buscar_watermark,
    atualizar_watermark,
)

from etl.control.buscar_chaves_dimensoes import (
    buscar_chaves_dimensoes,
)

from etl.staging.extrair_staging_dw import (
    extrair_stg_produto,
    extrair_stg_territorio,
    extrair_stg_tempo,
    extrair_stg_fato_venda,
)

from etl.transform.transformar_dim_produto import (
    transformar_dim_produto,
)

from etl.transform.transformar_dim_territorio import (
    transformar_dim_territorio,
)

from etl.transform.transformar_dim_tempo import (
    transformar_dim_tempo,
)

from etl.transform.transformar_fato_venda import (
    transformar_fato_venda,
)

from etl.load.carregar_dim_produto import (
    carregar_dim_produto,
)

from etl.load.carregar_dim_territorio import (
    carregar_dim_territorio,
)

from etl.load.carregar_dim_tempo import (
    carregar_dim_tempo,
)

from etl.load.carregar_fato_venda import (
    carregar_fato_venda,
)


# ============================================================
# DIMENSÃO PRODUTO
# ============================================================

def executar_dim_produto(conexao_postgres):
    """
    Executa a carga incremental de dw.dim_produto
    utilizando stg.produto como origem.
    """

    processo = "dim_produto"

    watermark = buscar_watermark(
        conexao_postgres,
        processo,
    )

    df_extraido = extrair_stg_produto(
        conexao_postgres,
        watermark,
    )

    if df_extraido.empty:
        return {
            "processo": processo,
            "extraidos": 0,
            "processados": 0,
        }

    df_transformado = transformar_dim_produto(
        df_extraido
    )

    resultado = carregar_dim_produto(
        conexao_postgres,
        df_transformado,
    )

    nova_data = pd.to_datetime(
        df_extraido["ModifiedDate"],
        errors="coerce",
    ).max()

    if pd.notna(nova_data):
        atualizar_watermark(
            conexao_postgres,
            processo,
            nova_data,
        )

    return {
        "processo": processo,
        "extraidos": len(df_extraido),
        "processados": resultado["processados"],
    }


# ============================================================
# DIMENSÃO TERRITÓRIO
# ============================================================

def executar_dim_territorio(conexao_postgres):
    """
    Executa a carga incremental de dw.dim_territorio
    utilizando stg.territorio como origem.
    """

    processo = "dim_territorio"

    watermark = buscar_watermark(
        conexao_postgres,
        processo,
    )

    df_extraido = extrair_stg_territorio(
        conexao_postgres,
        watermark,
    )

    if df_extraido.empty:
        return {
            "processo": processo,
            "extraidos": 0,
            "processados": 0,
        }

    df_transformado = transformar_dim_territorio(
        df_extraido
    )

    resultado = carregar_dim_territorio(
        conexao_postgres,
        df_transformado,
    )

    nova_data = pd.to_datetime(
        df_extraido["ModifiedDate"],
        errors="coerce",
    ).max()

    if pd.notna(nova_data):
        atualizar_watermark(
            conexao_postgres,
            processo,
            nova_data,
        )

    return {
        "processo": processo,
        "extraidos": len(df_extraido),
        "processados": resultado["processados"],
    }


# ============================================================
# DIMENSÃO TEMPO
# ============================================================

def executar_dim_tempo(conexao_postgres):
    """
    Atualiza dw.dim_tempo utilizando as datas
    existentes em stg.venda.

    A dimensão tempo permanece determinística e
    não utiliza watermark.
    """

    df_extraido = extrair_stg_tempo(
        conexao_postgres
    )

    df_transformado = transformar_dim_tempo(
        df_extraido
    )

    resultado = carregar_dim_tempo(
        conexao_postgres,
        df_transformado,
    )

    return {
        "processo": "dim_tempo",
        "extraidos": len(df_extraido),
        "processados": resultado["processados"],
    }


# ============================================================
# FATO VENDA
# ============================================================

def executar_fato_venda(conexao_postgres):
    """
    Executa a carga incremental de dw.fato_venda
    utilizando stg.venda como origem.
    """

    processo = "fato_venda"

    watermark = buscar_watermark(
        conexao_postgres,
        processo,
    )

    df_extraido = extrair_stg_fato_venda(
        conexao_postgres,
        watermark,
    )

    if df_extraido.empty:
        return {
            "processo": processo,
            "extraidos": 0,
            "processados": 0,
        }

    (
        df_produto,
        df_territorio,
    ) = buscar_chaves_dimensoes(
        conexao_postgres
    )

    df_transformado = transformar_fato_venda(
        df_extraido,
        df_produto,
        df_territorio,
    )

    resultado = carregar_fato_venda(
        conexao_postgres,
        df_transformado,
    )

    nova_data = pd.to_datetime(
        df_extraido["ModifiedDate"],
        errors="coerce",
    ).max()

    if pd.notna(nova_data):
        atualizar_watermark(
            conexao_postgres,
            processo,
            nova_data,
        )

    return {
        "processo": processo,
        "extraidos": len(df_extraido),
        "processados": resultado["processados"],
    }


# ============================================================
# PIPELINE COMPLETO DO DATA WAREHOUSE
# ============================================================

def executar_pipeline_dw(conexao_postgres):
    """
    Executa a carga completa do Data Warehouse
    utilizando somente a camada de staging.

    Ordem:
    1. dim_produto
    2. dim_territorio
    3. dim_tempo
    4. fato_venda

    A tabela fato é executada por último porque depende
    das chaves substitutas das dimensões.
    """

    resultados = []

    resultados.append(
        executar_dim_produto(
            conexao_postgres
        )
    )

    resultados.append(
        executar_dim_territorio(
            conexao_postgres
        )
    )

    resultados.append(
        executar_dim_tempo(
            conexao_postgres
        )
    )

    resultados.append(
        executar_fato_venda(
            conexao_postgres
        )
    )

    return resultados