from datetime import timedelta
from pathlib import Path

import pendulum

from airflow.sdk import dag, task

from airflow.providers.standard.operators.trigger_dagrun import (
    TriggerDagRunOperator,
)

from etl.conexoes import (
    conectar_sql_server,
    conectar_postgres,
)

from etl.staging.pipeline_staging import (
    carregar_stg_produto,
    carregar_stg_territorio,
    carregar_stg_venda,
)


@dag(
    dag_id="staging_adventureworks",
    description=(
        "Carga incremental do AdventureWorks2016 "
        "para a camada de staging PostgreSQL."
    ),
    schedule="0 2 * * *",
    start_date=pendulum.datetime(
        2026,
        1,
        1,
        tz="America/Bahia",
    ),
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=1),
    },
    tags=[
        "adventureworks",
        "staging",
        "etl",
        "incremental",
    ],
)
def staging_adventureworks():


    @task
    def testar_conexoes():

        sql_server = None
        postgres = None

        try:
            sql_server = conectar_sql_server()
            postgres = conectar_postgres()

            print(
                "Conexão com SQL Server validada."
            )

            print(
                "Conexão com PostgreSQL DW validada."
            )

            return {
                "sql_server": "ok",
                "postgres": "ok",
            }

        finally:
            if sql_server is not None:
                sql_server.close()

            if postgres is not None:
                postgres.close()

 
    @task
    def preparar_staging():
    
        caminho_sql = Path(
            "/opt/airflow/sql/03_staging.sql"
        )

        if not caminho_sql.exists():
            raise FileNotFoundError(
                f"Script não encontrado: {caminho_sql}"
            )

        sql = caminho_sql.read_text(
            encoding="utf-8-sig"
        )

        postgres = conectar_postgres()
        cursor = postgres.cursor()

        try:
            cursor.execute(sql)

            postgres.commit()

            print(
                "Estrutura da camada de staging "
                "validada/criada com sucesso."
            )

        except Exception:
            postgres.rollback()
            raise

        finally:
            cursor.close()
            postgres.close()

    @task
    def carregar_produto():
        sql_server = conectar_sql_server()
        postgres = conectar_postgres()

        try:
            resultado = carregar_stg_produto(
                sql_server,
                postgres,
            )

            print(
                "Resultado stg.produto:"
            )

            print(resultado)

            return resultado

        finally:
            sql_server.close()
            postgres.close()


    @task
    def carregar_territorio():
        sql_server = conectar_sql_server()
        postgres = conectar_postgres()

        try:
            resultado = carregar_stg_territorio(
                sql_server,
                postgres,
            )

            print(
                "Resultado stg.territorio:"
            )

            print(resultado)

            return resultado

        finally:
            sql_server.close()
            postgres.close()

 
    @task
    def carregar_venda():
        sql_server = conectar_sql_server()
        postgres = conectar_postgres()

        try:
            resultado = carregar_stg_venda(
                sql_server,
                postgres,
            )

            print(
                "Resultado stg.venda:"
            )

            print(resultado)

            return resultado

        finally:
            sql_server.close()
            postgres.close()


    inicio = testar_conexoes()

    estrutura = preparar_staging()

    produto = carregar_produto()
    territorio = carregar_territorio()
    venda = carregar_venda()


    disparar_dw = TriggerDagRunOperator(
        task_id="disparar_dw",
        trigger_dag_id="etl_adventureworks_dw",
        wait_for_completion=True,
        poke_interval=30,
        deferrable=True,
    )


    inicio >> estrutura

    estrutura >> [
        produto,
        territorio,
        venda,
    ]

    [
        produto,
        territorio,
        venda,
    ] >> disparar_dw


staging_adventureworks()