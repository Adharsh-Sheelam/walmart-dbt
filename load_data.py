"""Create the raw schema and import the supplied Walmart CSV files."""
import argparse
import csv
import os
import sys
import ssl
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "wallmart dataset"
TABLES = ("customers", "stores", "products", "employees", "orders", "order_items")


def load_env():
    path = ROOT / ".env.local"
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"\''))


def validate_files():
    for table in TABLES:
        path = DATASET / "data" / f"{table}.csv"
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file)
            header = next(reader, None)
            if not header or len(header) != len(set(header)):
                raise ValueError(f"Invalid header in {path.name}")
            count = 0
            for row in reader:
                count += 1
                if len(row) != len(header):
                    raise ValueError(f"{path.name}: invalid column count on line {reader.line_num}")
            print(f"{path.name}: {count} rows, {len(header)} columns")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate CSV files without connecting")
    args = parser.parse_args()
    stage = "validating files"
    try:
        validate_files()
        if args.check:
            return 0
        load_env()
        url = os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL")
        if not url:
            raise ValueError("Set DATABASE_URL_UNPOOLED or DATABASE_URL in .env.local or the environment")
        import pg8000.dbapi

        parts = urlsplit(url)
        options = parse_qs(parts.query)
        if parts.scheme not in ("postgres", "postgresql") or not parts.hostname:
            raise ValueError("Invalid PostgreSQL connection URL")
        stage = "connecting to the database"
        conn = pg8000.dbapi.connect(user=unquote(parts.username or ""), password=unquote(parts.password or ""), host=parts.hostname, port=parts.port or 5432, database=unquote(parts.path.lstrip("/")), timeout=15, ssl_context=ssl.create_default_context())
        try:
            if options.get("channel_binding", [""])[0] == "require" and getattr(getattr(conn, "auth", None), "mechanism_name", None) != "SCRAM-SHA-256-PLUS":
                raise ValueError("The database connection did not negotiate required channel binding")
            cur = conn.cursor()
            try:
                for statement in (DATASET / "ddl" / "walmart_schema.sql").read_text(encoding="utf-8").split(";"):
                    if statement.strip():
                        stage = "creating the database schema and tables"
                        cur.execute(statement)
                for table in TABLES:
                    stage = f"checking and importing {table}"
                    path = DATASET / "data" / f"{table}.csv"
                    with path.open(encoding="utf-8-sig", newline="") as file:
                        header = next(csv.reader(file))
                        file.seek(0)
                        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = 'raw' AND table_name = %s ORDER BY ordinal_position", (table,))
                        columns = [row[0] for row in cur.fetchall()]
                        if header != columns:
                            raise ValueError(f"{table}: CSV columns do not match the existing database table")
                        # Table names come only from the fixed TABLES list above.
                        temp = f'"stage_{table}"'
                        target = f'"raw"."{table}"'
                        cur.execute(f"CREATE TEMP TABLE {temp} AS SELECT * FROM {target} WITH NO DATA")
                        cur.execute(f"COPY {temp} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)", stream=file)
                        cur.execute(f"INSERT INTO {target} SELECT * FROM {temp} ON CONFLICT DO NOTHING")
                        print(f"{table}: inserted {cur.rowcount} new rows")
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                cur.close()
        finally:
            conn.close()
        print("Setup committed successfully.")
        return 0
    except (OSError, ValueError, ImportError) as exc:
        print(f"Setup failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        # Database exceptions can include connection details; report their class only.
        details = exc.args[0] if exc.args and isinstance(exc.args[0], dict) else {}
        code = details.get("C", "unknown")
        print(f"Setup failed while {stage}: {type(exc).__name__} (SQLSTATE: {code}). No database changes were committed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
