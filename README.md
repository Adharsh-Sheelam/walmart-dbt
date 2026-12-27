# Walmart Data Engineering Project

A CSV-to-PostgreSQL ingestion project for Walmart retail data. The Python loader creates six tables in the `raw` schema and imports the supplied datasets into an existing Neon database.

## Project structure

```text
Walmart/
|-- wallmart dataset/
|   |-- data/                 # Six source CSV files
|   `-- ddl/
|       `-- walmart_schema.sql
|-- load_data.py              # Validate files, create tables, and load data
|-- pyproject.toml            # Python dependencies
|-- uv.lock                   # Locked Python dependencies
|-- neon.ts                   # Optional Neon branch configuration
|-- package.json              # Neon configuration dependencies
`-- README.md
```

The folder name `wallmart dataset` is intentional and matches the loader paths.

## Tables

| Table | Primary key | Contents |
| --- | --- | --- |
| `raw.customers` | `customer_id` | Customer contact and location details |
| `raw.stores` | `store_id` | Store names and locations |
| `raw.products` | `product_id` | Product categories, brands, and prices |
| `raw.employees` | `employee_id` | Employee and store assignments |
| `raw.orders` | `order_id` | Order timestamps, payment methods, statuses, and totals |
| `raw.order_items` | `order_item_id` | Products, quantities, and amounts per order |

See the [DDL](./wallmart%20dataset/ddl/walmart_schema.sql) for column definitions. It creates a schema and tables, not a database. Related ID columns are present, but foreign-key constraints are not defined.

## Requirements

- Python 3.11 or later
- `uv` for dependency installation, or `pip` in a virtual environment
- An existing PostgreSQL database, such as one hosted on Neon

Node.js and the Neon configuration packages are optional for loading CSVs. The loader uses `pg8000`, not the Neon management API; no Neon API key or MCP sign-in is required.

## Setup

```sh
git clone https://github.com/Adharsh-Sheelam/Walmart.git
cd Walmart
uv sync
```

Alternatively, activate a Python virtual environment and run `pip install -e .`.

Create a private `.env.local` file in the project root:

```dotenv
DATABASE_URL_UNPOOLED=postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require
```

Replace the placeholders with the direct connection string for your intended database. URL-encode special characters in credentials. The database name may differ from the Neon project name.

The loader prefers `DATABASE_URL_UNPOOLED` and falls back to `DATABASE_URL`. Existing process environment variables take precedence over values in `.env.local`. Local environment files are excluded from Git.

## Validate and load

Validate CSV headers and column counts without connecting to a database:

```sh
uv run python load_data.py --check
```

Create the schema and tables, then import the data:

```sh
uv run python load_data.py
```

### Import behavior

- Reads the six CSV files from [wallmart dataset/data](./wallmart%20dataset/data/).
- Applies [walmart_schema.sql](./wallmart%20dataset/ddl/walmart_schema.sql).
- Verifies that each target table's column names and order match its CSV header.
- Loads through temporary staging tables using PostgreSQL `COPY`.
- Skips rows that conflict with existing primary keys; existing rows are not updated.
- Commits the complete import in one transaction and rolls it back on failure.
- Validates the server TLS certificate and checks channel binding when the connection URL requires it.

CSV validation checks file structure, not all SQL data types or relationships. The loader does not migrate existing table definitions. Verify the target database before importing.

## Query the latest 10 orders

Run this SQL in your database client or Neon SQL Editor:

```sql
SELECT order_id, customer_id, store_id, order_timestamp,
       payment_method, order_status, total_amount
FROM raw.orders
ORDER BY order_timestamp DESC NULLS LAST, order_id DESC
LIMIT 10;
```

## Troubleshooting

- **Missing CSV or DDL:** keep the dataset folder structure shown above.
- **Column mismatch:** compare the CSV header with the existing database table; the loader does not alter its columns.
- **Connection failure:** check the database name, credentials, network access, and direct connection endpoint.
- **Expired browser authorization:** restart sign-in from the CLI or MCP client that initiated it. This management sign-in is separate from the loader's database credentials.
