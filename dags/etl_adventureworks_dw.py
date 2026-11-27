from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task

from etl.conexoes import conectar_postgres

from etl.incremental.pipeline_dw_staging import (
    executar_dim_produto,
    executar_dim_territorio,
    executar_dim_tempo,
    executar_fato_venda,
)


@dag(
    dag_id="etl_adventureworks_dw",
    description=(
        "Carga incremental da camada de staging "
        "para o Data Warehouse AdventureWorks."
    ),
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=1),
    },
    tags=[
        "adventureworks",
        "dw",
        "etl",
        "incremental",
        "staging",
    ],
)
def etl_adventureworks_dw():

    # ========================================================
    # TESTAR POSTGRESQL
    # ========================================================

    @task
    def testar_conexao_dw():
        """
        Valida a conexão com o PostgreSQL que contém
        tanto a camada de staging quanto o Data Warehouse.
        """

        postgres = None

        try:
            postgres = conectar_postgres()

            print(
                "Conexão com PostgreSQL DW "
                "validada com sucesso."
            )

            return {
                "postgres_dw": "ok"
            }

        finally:
            if postgres is not None:
                postgres.close()

    # ========================================================
    # PREPARAR STAR SCHEMA
    # ========================================================

    @task
    def preparar_star_schema():
        """
        Cria ou valida automaticamente a estrutura
        dimensional do Data Warehouse.

        Executa:
        01_modelo_fisico_dw_postgresql_final.sql
        02_controle_etl.sql

        Os scripts são idempotentes, portanto podem
        ser executados novamente sem recriar ou
        duplicar estruturas existentes.
        """

        arquivos_sql = [
            Path(
                "/opt/airflow/sql/"
                "01_modelo_fisico_dw_postgresql_final.sql"
            ),
            Path(
                "/opt/airflow/sql/"
                "02_controle_etl.sql"
            ),
        ]

        postgres = conectar_postgres()
        cursor = postgres.cursor()

        try:

            for caminho in arquivos_sql:

                if not caminho.exists():
                    raise FileNotFoundError(
                        f"Script não encontrado: {caminho}"
                    )

                sql = caminho.read_text(
                    encoding="utf-8-sig"
                )

                print(
                    f"Executando script: {caminho.name}"
                )

                cursor.execute(sql)

            postgres.commit()

            print(
                "Star Schema e estruturas de controle "
                "validados/criados com sucesso."
            )

        except Exception:
            postgres.rollback()
            raise

        finally:
            cursor.close()
            postgres.close()

    # ========================================================
    # DIM PRODUTO
    # ========================================================

    @task
    def carregar_dim_produto():

        postgres = conectar_postgres()

        try:
            resultado = executar_dim_produto(
                postgres
            )

            print("Resultado dim_produto:")
            print(resultado)

            return resultado

        finally:
            postgres.close()

    # ========================================================
    # DIM TERRITÓRIO
    # ========================================================

    @task
    def carregar_dim_territorio():

        postgres = conectar_postgres()

        try:
            resultado = executar_dim_territorio(
                postgres
            )

            print("Resultado dim_territorio:")
            print(resultado)

            return resultado

        finally:
            postgres.close()

    # ========================================================
    # DIM TEMPO
    # ========================================================

    @task
    def carregar_dim_tempo():

        postgres = conectar_postgres()

        try:
            resultado = executar_dim_tempo(
                postgres
            )

            print("Resultado dim_tempo:")
            print(resultado)

            return resultado

        finally:
            postgres.close()

    # ========================================================
    # FATO VENDA
    # ========================================================

    @task
    def carregar_fato_venda():

        postgres = conectar_postgres()

        try:
            resultado = executar_fato_venda(
                postgres
            )

            print("Resultado fato_venda:")
            print(resultado)

            return resultado

        finally:
            postgres.close()

    # ========================================================
    # DEPENDÊNCIAS
    # ========================================================

    inicio = testar_conexao_dw()

    estrutura = preparar_star_schema()

    produto = carregar_dim_produto()
    territorio = carregar_dim_territorio()
    tempo = carregar_dim_tempo()

    fato = carregar_fato_venda()

    inicio >> estrutura

    estrutura >> [
        produto,
        territorio,
        tempo,
    ]

    [
        produto,
        territorio,
        tempo,
    ] >> fato


etl_adventureworks_dw()