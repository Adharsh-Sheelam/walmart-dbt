# Walmart dbt project

This project is a work in progress for transforming Walmart retail data in Databricks with dbt. The six source tables are declared in `walmart_project/models/source/sources.yml`, and the orders transformation is in `walmart_project/models/silver_technical/`.

## Setup

1. Install Python 3.11 or later and uv.
2. Run `uv sync` from the repository root.
3. Configure a dbt Databricks profile named `walmart_project`. Copy `walmart_project/profiles.example.yml` to `walmart_project/profiles.yml` and set the environment variables for your workspace, warehouse, and token. Keep your token and `profiles.yml` private.
4. From the `walmart_project` directory, run:

   ```sh
   uv run dbt debug --profiles-dir .
   uv run dbt parse --profiles-dir .
   uv run dbt build --profiles-dir .
   ```

The source configuration expects the `customers`, `employees`, `order_items`, `orders`, `products`, and `stores` tables in the Databricks `walmart.bronze` schema. Adjust the source configuration to match your environment. dbt transforms existing tables; it does not ingest or stream data into them.

## Existing PostgreSQL loader

The repository also retains the earlier `load_data.py` and schema DDL. Its CSV input files are not included in Git. To use that optional loader, supply compatible CSV files under `wallmart dataset/data/` and configure the database connection. This loader is separate from the Databricks dbt pipeline.

The project does not currently include a scheduler or a streaming ingestion service.
