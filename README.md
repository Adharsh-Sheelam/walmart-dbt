# Walmart dbt project

This work-in-progress project transforms Walmart retail data in Databricks using dbt. It declares six bronze sources and currently builds an orders model.

```text
walmart.bronze.orders → stg_orders → orders_t
```

`stg_orders` is a view over the source table. `orders_t` is an incremental model containing active orders. The other five source tables are declared for future models; they do not yet have transformations.

## Project layout

- `walmart_project/models/source/`: Databricks source declarations.
- `walmart_project/models/staging/`: staging models.
- `walmart_project/models/silver_technical/`: incremental transformations and data tests.
- `walmart_project/profiles.example.yml`: connection template using environment variables.

## Setup

1. Install Python 3.11 or later and uv.
2. Run `uv sync` from the repository root.
3. Configure a dbt Databricks profile named `walmart_project`. Copy `walmart_project/profiles.example.yml` to `walmart_project/profiles.yml` and set `DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH`, and `DATABRICKS_TOKEN` in your environment. Set the catalog and target schema in the profile to match your Databricks environment. Keep your token and `profiles.yml` private.
4. From the `walmart_project` directory, run:

   ```sh
   uv run dbt debug --profiles-dir .
   uv run dbt parse --profiles-dir .
   uv run dbt build --profiles-dir .
   ```

The source configuration expects the `customers`, `employees`, `order_items`, `orders`, `products`, and `stores` tables in the Databricks `walmart.bronze` schema. Adjust the source configuration to match your environment. dbt transforms existing tables; it does not ingest or stream data into them. Source data and credentials are not committed to this repository.

To check the configured sources and view lineage without building tables, use `uv run dbt ls --resource-type source --profiles-dir .` and open the dbt lineage view in your editor. Run commands from the `walmart_project` directory.

## Orders model

`orders_t` incrementally processes active orders using `updated_timestamp` as a watermark and `order_id` as the merge key. dbt tests check that the resulting order IDs are present and unique. Changes older than the current watermark, records with null update timestamps, and orders that become inactive need a defined handling strategy; the current incremental model does not reconcile them. A full refresh rebuilds the model from the active source rows:

```sh
uv run dbt build --select orders_t --full-refresh --profiles-dir .
```

Ingestion, scheduling, and the required data freshness are yet to be decided. Until then, run the project manually; this is not a streaming pipeline.
