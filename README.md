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

The source configuration expects the `customers`, `employees`, `order_items`, `orders`, `products`, and `stores` tables in the Databricks `walmart.bronze` schema. Adjust the source configuration to match your environment. dbt transforms existing tables; it does not ingest or stream data into them. Source data and credentials are not committed to this repository.

## Orders model

`orders_t` incrementally processes active orders using `updated_timestamp` as a watermark and `order_id` as the merge key. dbt tests check that the resulting order IDs are present and unique. Changes older than the current watermark, records with null update timestamps, and orders that become inactive need a defined handling strategy; the current incremental model does not reconcile them. A full refresh rebuilds the model from the active source rows:

```sh
uv run dbt build --select orders_t --full-refresh --profiles-dir .
```

Ingestion, scheduling, and the required data freshness are yet to be decided. Until then, run the project manually; this is not a streaming pipeline.
