# Persistent Postgres Database

The working knowledge base now uses Postgres instead of the default local SQLite file.

## Why

The previous setup used `sqlite:///./pokerbot.db` by default. API tests reset the SQLAlchemy metadata before each test, so any test run could delete working solution data if it used the same database URL.

Postgres gives us a persistent service and safer operational separation:

- working data lives in the Docker volume `pokerbot_postgres_data`;
- tests use a separate local SQLite file;
- mass seed filling can continue without being erased by pytest.

## Runtime Database

The local runtime database URL is stored in `.env.local`:

```text
DATABASE_URL=postgresql+psycopg2://pokerbot:pokerbot@127.0.0.1:5433/pokerbot
```

The backend loads `.env.local` before creating the SQLAlchemy engine.

Start Postgres:

```powershell
docker compose up -d postgres
```

Check Postgres:

```powershell
docker compose ps postgres
```

## Test Isolation

`apps/api/tests/conftest.py` forces tests to use:

```text
sqlite:///.../test_pokerbot.db
```

It also refuses to run if the test process is pointed at a non-test database.

## Migration

Current SQLite data was migrated with:

```powershell
python scripts/migrate_sqlite_to_postgres.py --sqlite pokerbot.db --postgres-url postgresql+psycopg2://pokerbot:pokerbot@127.0.0.1:5433/pokerbot --replace
```

Imported production-relevant rows included:

- 1002 spot definitions;
- 1002 spot pack items;
- 1002 batch solve items;
- 37 solution records;
- 2 knowledge-base builds.

## Continue Mass Fill

The current large seed pack is:

```text
config/kb_seed/btn_vs_bb_flop_mass_1000.json
```

Continue filling:

```powershell
.\scripts\run_mass_seed_fill.ps1 -Config config\kb_seed\btn_vs_bb_flop_mass_1000.json -RunItems 100 -Chunks 10 -LogPath reports\mass_seed_fill_postgres.log
```

Check progress:

```powershell
python scripts/seed_kb_mvp.py --config config/kb_seed/btn_vs_bb_flop_mass_1000.json --mode inventory
```

Check all mass-fill seed configs:

```powershell
python scripts/kb_mass_fill_status.py --strict-db
```

Stop the active worker if needed:

```powershell
Stop-Process -Id <PID>
```
