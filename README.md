# Projeto de Análise e Fluxo de Dados — OLAP e ETL

Projeto acadêmico desenvolvido na disciplina **Projeto de Análise e Fluxo de Dados — OLAP e ETL**, com foco em **modelagem multidimensional, Data Warehouse, staging, ETL incremental, orquestração com Apache Airflow e indicadores analíticos** utilizando a base **AdventureWorks2016**.

O projeto utiliza o processo de **vendas** como escopo analítico principal. A partir da análise do banco OLTP AdventureWorks, foi definido um **Star Schema** com uma tabela fato no nível de item de pedido e três dimensões analíticas.

---

## Objetivo

Construir um Data Warehouse a partir do banco **AdventureWorks2016**, aplicando os seguintes conceitos:

- análise de um modelo OLTP;
- definição de indicadores de negócio;
- modelagem multidimensional em **Star Schema**;
- implementação do Data Warehouse no **PostgreSQL**;
- desenvolvimento de uma **ETL incremental em Python**;
- criação de uma camada intermediária de **staging**;
- orquestração com **Apache Airflow**;
- execução automática diária;
- criação e validação automática do Star Schema pelo Airflow;
- validação dos indicadores por meio de consultas SQL.

---

## Arquitetura do projeto

A arquitetura final utiliza duas DAGs encadeadas pelo Apache Airflow:

```text
AdventureWorks2016
SQL Server / OLTP
        |
        | extração incremental
        v
+-----------------------------+
| DAG staging_adventureworks  |
+-----------------------------+
        |
        v
PostgreSQL
schema stg
        |
        +--> stg.produto
        +--> stg.territorio
        +--> stg.venda
        |
        | TriggerDagRunOperator
        v
+-----------------------------+
| DAG etl_adventureworks_dw   |
+-----------------------------+
        |
        | cria/valida o Star Schema
        | transforma e carrega
        v
PostgreSQL
schema dw
        |
        +--> dw.dim_produto
        +--> dw.dim_tempo
        +--> dw.dim_territorio
        +--> dw.fato_venda
        |
        v
Consultas SQL / KPIs
```

A DAG `staging_adventureworks` está programada com:

```text
0 2 * * *
```

portanto é executada **todos os dias às 02:00**, no fuso `America/Bahia`.

Ao concluir a carga de staging com sucesso, a task `disparar_dw` aciona automaticamente a DAG `etl_adventureworks_dw`. A DAG do Data Warehouse permanece sem agendamento próprio, evitando que seja executada antes do staging.

### Tecnologias

- **SQL Server** — banco de origem AdventureWorks2016
- **SQL Server Management Studio (SSMS)** — exploração do OLTP
- **Python** — implementação da ETL
- **Pandas** — transformação e manipulação dos dados
- **PyODBC** — conexão Python → SQL Server
- **Psycopg2** — conexão Python → PostgreSQL
- **PostgreSQL** — staging e Data Warehouse
- **Apache Airflow 3.3.1** — orquestração das cargas
- **Docker / Docker Compose** — infraestrutura reproduzível
- **DBeaver** — administração, consultas e visualização do Star Schema
- **Git / GitHub** — versionamento do projeto

---

## Escopo analítico

Embora o AdventureWorks contenha diferentes áreas de negócio, como produção, compras, pessoas e recursos humanos, este projeto delimita o Data Warehouse ao processo de **vendas**.

A escolha foi realizada porque os indicadores definidos concentram-se em:

- receita;
- quantidade vendida;
- pedidos;
- descontos;
- custos;
- margens;
- produtos;
- territórios;
- análise temporal.

---

## Granularidade

A granularidade definida para a tabela fato é:

> **1 registro da `fato_venda` = 1 item de pedido de venda**

A principal origem transacional é:

```text
Sales.SalesOrderDetail
```

O pedido é identificado na fato por:

```text
sales_order_id
```

como uma **dimensão degenerada**.

O item é rastreado por:

```text
sales_order_detail_id
```

---

## Camada de Staging

A camada de staging foi criada no schema PostgreSQL:

```text
stg
```

Estrutura:

```text
adventureworks_dw
└── stg
    ├── produto
    ├── territorio
    └── venda
```

O staging funciona como uma área intermediária entre o OLTP e o modelo dimensional:

```text
SQL Server
    |
    v
STAGING
    |
    v
Transformações
    |
    v
DATA WAREHOUSE
```

### `stg.produto`

Armazena os produtos extraídos do AdventureWorks antes da transformação dimensional.

### `stg.territorio`

Armazena os territórios de vendas extraídos do AdventureWorks.

### `stg.venda`

Armazena os itens dos pedidos de venda antes da carga no Star Schema.

O grão é protegido pela chave composta:

```text
sales_order_id
+
sales_order_detail_id
```

O staging possui controle incremental próprio em:

```text
controle.etl_watermark_staging
```

Processos controlados:

```text
stg_produto
stg_territorio
stg_venda
```

---

## Star Schema

O modelo multidimensional possui uma tabela fato e três dimensões:

```text
                     DIM_TEMPO
                         |
                         |
DIM_PRODUTO ------ FATO_VENDA ------ DIM_TERRITORIO
```

### `dw.fato_venda`

Representa os itens dos pedidos de venda.

Principais campos:

```text
sk_venda
sales_order_id
sales_order_detail_id

sk_tempo
sk_produto
sk_territorio

quantidade
preco_unitario
percentual_desconto_item
valor_receita

valor_bruto_item
valor_desconto
custo_unitario_aplicado
origem_custo
custo_total
margem_bruta
```

### `dw.dim_produto`

Consolida informações provenientes de:

```text
Production.Product
Production.ProductSubcategory
Production.ProductCategory
```

Principais atributos:

```text
sk_produto
product_id_oltp
nome_produto
numero_produto
cor
tamanho
nome_subcategoria
nome_categoria
preco_lista
```

A hierarquia analítica é:

```text
Categoria
   |
Subcategoria
   |
Produto
```

### `dw.dim_tempo`

Dimensão de calendário utilizada para análises temporais.

Principais atributos:

```text
sk_tempo
data_completa
dia
mes
nome_mes
trimestre
ano
dia_semana
nome_dia_semana
semana_ano
fim_de_semana
```

Intervalo inicial previsto:

```text
31/05/2011 até 30/06/2014
```

### `dw.dim_territorio`

Origem principal:

```text
Sales.SalesTerritory
```

Principais atributos:

```text
sk_territorio
territory_id_oltp
nome_territorio
codigo_pais
grupo_territorial
```

---

## Indicadores do projeto

Foram selecionados 10 KPIs para análise do processo de vendas.

1. **Receita de vendas**
2. **Quantidade total de itens vendidos**
3. **Quantidade de pedidos**
4. **Ticket médio**
5. **Desconto total concedido**
6. **Percentual médio de desconto**
7. **Margem bruta**
8. **Margem bruta percentual**
9. **Receita por produto**
10. **Receita por território**

### Ticket médio

A fórmula adotada no Data Warehouse é:

```text
SUM(valor_receita)
-------------------------------
COUNT(DISTINCT sales_order_id)
```

Essa decisão mantém o cálculo compatível com a granularidade de item da tabela fato.

---

## Regras de transformação

### Valor bruto do item

```text
valor_bruto_item =
quantidade * preco_unitario
```

### Valor do desconto

```text
valor_desconto =
quantidade
* preco_unitario
* percentual_desconto_item
```

### Valor da receita

```text
valor_receita =
Sales.SalesOrderDetail.LineTotal
```

### Custo

O custo do produto deve considerar a data da venda.

A ETL deverá:

1. procurar o custo vigente em `Production.ProductCostHistory`;
2. caso não exista custo histórico correspondente, utilizar `Production.Product.StandardCost` como fallback.

```text
ProductCostHistory.StandardCost
            |
            | se não encontrado
            v
Product.StandardCost
```

A origem será registrada na fato como:

```text
HISTORICO
FALLBACK_ATUAL
```

### Custo total

```text
custo_total =
quantidade * custo_unitario_aplicado
```

### Margem bruta

```text
margem_bruta =
valor_receita - custo_total
```

### Produto sem classificação

Produtos sem subcategoria ou categoria devem ser carregados como:

```text
Não classificado
```

### Membros técnicos

As dimensões Produto e Território possuem membro técnico:

```text
sk = -1
```

utilizado para registros não informados ou chaves dimensionais não resolvidas.

---

## ETL incremental

A arquitetura utiliza **dois controles incrementais independentes**.

### SQL Server → Staging

Tabela de controle:

```text
controle.etl_watermark_staging
```

Processos:

```text
stg_produto
stg_territorio
stg_venda
```

### Staging → Data Warehouse

Tabela de controle:

```text
controle.etl_watermark
```

Processos:

```text
dim_produto
dim_territorio
fato_venda
```

O principal campo utilizado no controle incremental é `ModifiedDate`, armazenado no staging como `source_modified_date`.

Na primeira execução:

```text
ultima_execucao = NULL
```

e ocorre uma carga histórica.

Nas execuções seguintes, somente registros novos ou modificados são processados.

As cargas utilizam `ON CONFLICT` para garantir reexecução sem duplicidades.

---

## Ordem de carga

### DAG `staging_adventureworks`

```text
1. testar_conexoes
2. preparar_staging
3. carregar_produto / carregar_territorio / carregar_venda
4. disparar_dw
```

As três cargas de staging podem ocorrer em paralelo após a preparação da estrutura.

### DAG `etl_adventureworks_dw`

```text
1. testar_conexao_dw
2. preparar_star_schema
3. carregar_dim_produto / carregar_dim_territorio / carregar_dim_tempo
4. carregar_fato_venda
```

As dimensões são carregadas antes da fato para garantir a resolução das chaves substitutas.

---

## Modelo físico PostgreSQL

O banco do Data Warehouse é:

```text
adventureworks_dw
```

O schema utilizado é:

```text
dw
```

Estrutura:

```text
adventureworks_dw
└── dw
    ├── dim_tempo
    ├── dim_produto
    ├── dim_territorio
    └── fato_venda
```

O script de criação do modelo físico está em:

```text
sql/01_modelo_fisico_dw_postgresql_final.sql
```

A DAG `etl_adventureworks_dw` possui a task `preparar_star_schema`, responsável por executar automaticamente:

```text
sql/01_modelo_fisico_dw_postgresql_final.sql
sql/02_controle_etl.sql
```

Os scripts utilizam `IF NOT EXISTS` e `ON CONFLICT DO NOTHING`, permitindo criar a estrutura em um banco novo ou apenas validá-la quando já existe.

O DDL contém:

- `PRIMARY KEY`;
- `FOREIGN KEY`;
- `NOT NULL`;
- `UNIQUE`;
- `CHECK`;
- valores padrão;
- membros técnicos;
- índices;
- comentários de documentação.

---

## Estrutura atual do repositório

```text
.
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml
│
├── dags/
│   ├── staging_adventureworks.py
│   └── etl_adventureworks_dw.py
│
├── sql/
│   ├── 01_modelo_fisico_dw_postgresql_final.sql
│   ├── 02_controle_etl.sql
│   ├── 03_staging.sql
│   └── 04_kpis_final.sql
│
├── etl/
│   ├── conexoes.py
│   ├── extract/
│   ├── transform/
│   ├── load/
│   ├── control/
│   ├── staging/
│   │   ├── __init__.py
│   │   ├── pipeline_staging.py
│   │   └── extrair_staging_dw.py
│   └── incremental/
│       ├── pipeline_incremental.py
│       └── pipeline_dw_staging.py
│
├── docs/
├── config/
├── data/
└── plugins/
```

O arquivo `pipeline_incremental.py` representa a implementação anterior direta `SQL Server → DW`. A arquitetura utilizada pelas DAGs atuais é:

```text
SQL Server → Staging → DW
```

---

## Configuração do ambiente

### 1. Preparar o `.env`

```powershell
Copy-Item .env.example .env
```

Preencha as credenciais localmente.

> O arquivo `.env` real não deve ser versionado.

### 2. Inicializar o Airflow

```powershell
docker compose up airflow-init
```

### 3. Subir os serviços

```powershell
docker compose up -d
```

### 4. Verificar o ambiente

```powershell
docker compose ps
```

O Airflow fica disponível em:

```text
http://localhost:8080
```

### Airflow Connections

O projeto utiliza:

```text
adventureworks_sqlserver
postgres_dw
```

A Connection `adventureworks_sqlserver` aponta para o SQL Server no host através de `host.docker.internal:1433`.

A Connection `postgres_dw` utiliza a rede Docker:

```text
postgres-dw:5432
```

A porta externa do DW pode ser configurada por `DW_POSTGRES_HOST_PORT`.

---

## Variáveis de ambiente

As credenciais não devem ser armazenadas diretamente no código.

Exemplo de variáveis utilizadas:

```env
SQLSERVER_DRIVER=ODBC Driver 18 for SQL Server
SQLSERVER_HOST=host.docker.internal
SQLSERVER_PORT=1433
SQLSERVER_DATABASE=AdventureWorks2016
SQLSERVER_USER=
SQLSERVER_PASSWORD=

DW_POSTGRES_HOST=postgres-dw
DW_POSTGRES_PORT=5432
DW_POSTGRES_HOST_PORT=55433
DW_POSTGRES_DB=adventureworks_dw
DW_POSTGRES_USER=
DW_POSTGRES_PASSWORD=
```

O arquivo real `.env` deve permanecer fora do Git.

---

## Criando o Data Warehouse

A criação do Star Schema é automatizada pela task:

```text
preparar_star_schema
```

da DAG:

```text
etl_adventureworks_dw
```

Ela executa:

```text
sql/01_modelo_fisico_dw_postgresql_final.sql
sql/02_controle_etl.sql
```

Para validar a estrutura:

```sql
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema = 'dw'
ORDER BY table_name;
```

Resultado esperado:

```text
dw | dim_produto
dw | dim_tempo
dw | dim_territorio
dw | fato_venda
```

---

## Valores de referência para validação

Após a carga histórica completa, os seguintes valores podem ser usados como referência para conferência.

### Quantidades

```text
Staging:
stg.produto       504
stg.territorio     10
stg.venda      121317

Data Warehouse:
dw.dim_produto       505
dw.dim_territorio     11
dw.dim_tempo        1127
dw.fato_venda     121317
```

A diferença entre staging e DW em Produto e Território ocorre devido ao membro técnico `-1`.

### Valores financeiros aproximados

```text
Valor bruto:
110.373.889,3134

Desconto total:
527.507,9262

Valor da receita:
109.846.381,399888
```

Esses valores devem ser comparados com os resultados obtidos após a ETL.

---

## Consultas dos KPIs

As consultas finais dos indicadores deverão ser mantidas em:

```text
sql/04_kpis_final.sql
```

Exemplos:

### Receita de vendas

```sql
SELECT
    SUM(valor_receita) AS receita_vendas
FROM dw.fato_venda;
```

### Quantidade de itens vendidos

```sql
SELECT
    SUM(quantidade) AS itens_vendidos
FROM dw.fato_venda;
```

### Quantidade de pedidos

```sql
SELECT
    COUNT(DISTINCT sales_order_id) AS quantidade_pedidos
FROM dw.fato_venda;
```

### Ticket médio

```sql
SELECT
    SUM(valor_receita)
    / NULLIF(COUNT(DISTINCT sales_order_id), 0)
        AS ticket_medio
FROM dw.fato_venda;
```

---

## Arquivos que não devem ser versionados

Não enviar para o GitHub:

```text
.env
*.backup
*.bak
.venv/
venv/
__pycache__/
*.pyc
```

O backup `adventureworks_dw.backup` pode ser compartilhado separadamente para facilitar a restauração do DW, mas o repositório deve ser capaz de reconstruir sua estrutura através do script SQL.

---

## Documentação

A documentação do projeto deverá conter, entre outros itens:

- análise do AdventureWorks OLTP;
- definição e justificativa dos KPIs;
- definição da granularidade;
- modelagem da tabela fato;
- modelagem das dimensões;
- Star Schema;
- dicionário de dados;
- camada de staging;
- mapeamento OLTP → Staging → DW;
- estratégia de ETL incremental;
- watermarks independentes;
- DAGs e dependências do Apache Airflow;
- implementação do Data Warehouse;
- consultas SQL dos indicadores.

---

## Status atual

```text
Análise do AdventureWorks                         ✅
Definição dos 10 KPIs                            ✅
Definição da granularidade                        ✅
Modelagem da FatoVenda                            ✅
Modelagem das dimensões                           ✅
Star Schema conceitual e físico                   ✅
Dicionário de dados                               ✅
Mapeamento OLTP → Staging → DW                    ✅
Modelo físico PostgreSQL                          ✅
Criação automática do Star Schema pelo Airflow    ✅
Camada de staging                                 ✅
DAG exclusiva de staging                          ✅
ETL incremental SQL Server → Staging              ✅
ETL incremental Staging → DW                      ✅
Watermarks independentes                          ✅
Carga das dimensões                               ✅
Carga da FatoVenda                                ✅
Orquestração com Apache Airflow                   ✅
Encadeamento automático das DAGs                  ✅
Agendamento diário às 02:00                       ✅
Retries e tratamento de falhas                    ✅
Validação de integridade                          ✅
Validação dos 10 KPIs                             ✅
Documentação técnica                              ✅
Artigo final                                      🚧
```

---

## Referências

- Microsoft — AdventureWorks Sample Databases
- AdventureWorks2016
- PostgreSQL
- Apache Airflow
- Docker
- Python
- Pandas
- DBeaver
- Star Schema / Modelagem Multidimensional
- Guia de Elaboração de Trabalhos Acadêmicos do UniSales

---

## Autor

Projeto acadêmico individual desenvolvido para a disciplina **Projeto de Análise e Fluxo de Dados — OLAP e ETL — UniSales**.
