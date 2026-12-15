from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import MetaData, create_engine, inspect, text


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.db.models import Base  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate the local SQLite pokerbot DB into Postgres.")
    parser.add_argument("--sqlite", default=str(ROOT / "pokerbot.db"))
    parser.add_argument("--postgres-url", default=os.getenv("POSTGRES_DATABASE_URL") or os.getenv("DATABASE_URL"))
    parser.add_argument("--replace", action="store_true", help="Drop and recreate Postgres tables before import.")
    args = parser.parse_args()

    if not args.postgres_url:
        raise SystemExit("Postgres URL is required via --postgres-url or DATABASE_URL.")
    if not args.postgres_url.startswith("postgresql"):
        raise SystemExit(f"Refusing to migrate into a non-Postgres URL: {args.postgres_url}")

    sqlite_path = Path(args.sqlite)
    if not sqlite_path.exists():
        raise SystemExit(f"SQLite DB not found: {sqlite_path}")

    sqlite_engine = create_engine(f"sqlite:///{sqlite_path}")
    postgres_engine = create_engine(args.postgres_url)

    if args.replace:
        Base.metadata.drop_all(bind=postgres_engine)
    Base.metadata.create_all(bind=postgres_engine)

    source_meta = MetaData()
    source_meta.reflect(bind=sqlite_engine)
    target_meta = MetaData()
    target_meta.reflect(bind=postgres_engine)

    migrated = {}
    with sqlite_engine.connect() as source, postgres_engine.begin() as target:
        for table_name in Base.metadata.tables.keys():
            if table_name not in source_meta.tables or table_name not in target_meta.tables:
                continue
            source_table = source_meta.tables[table_name]
            target_table = target_meta.tables[table_name]
            source_columns = [column.name for column in source_table.columns]
            target_columns = [column.name for column in target_table.columns]
            columns = [column for column in source_columns if column in target_columns]
            rows = [dict(row._mapping) for row in source.execute(source_table.select()).fetchall()]
            if not rows:
                migrated[table_name] = 0
                continue
            payload = [{column: row.get(column) for column in columns} for row in rows]
            target.execute(target_table.insert(), payload)
            migrated[table_name] = len(payload)

        _reset_postgres_sequences(target, postgres_engine)

    print("Migrated rows:")
    for table_name, count in migrated.items():
        print(f"{table_name}: {count}")
    return 0


def _reset_postgres_sequences(connection, engine) -> None:
    inspector = inspect(engine)
    for table_name in inspector.get_table_names():
        columns = inspector.get_columns(table_name)
        if not any(column["name"] == "id" for column in columns):
            continue
        sequence_name = connection.execute(text("SELECT pg_get_serial_sequence(:table_name, 'id')"), {"table_name": table_name}).scalar()
        if sequence_name:
            connection.execute(
                text("SELECT setval(:sequence_name, COALESCE((SELECT MAX(id) FROM " + table_name + "), 0) + 1, false)"),
                {"sequence_name": sequence_name},
            )


if __name__ == "__main__":
    raise SystemExit(main())
