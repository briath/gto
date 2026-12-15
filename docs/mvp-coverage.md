# MVP Coverage

MVP coverage answers a practical question:

```text
Which parts of the first MVP can the app answer now, and which spots should we solve next?
```

## Endpoints

### Read Coverage

```text
GET /mvp/coverage
```

Returns:

- target cell count;
- covered cell count;
- exact-ready cell count;
- coverage percent;
- distributions by stack, board texture, hero bucket, and status;
- top missing cells.

### Preview Missing Spots

```text
POST /mvp/coverage/generate-missing-preview
```

Body:

```json
{
  "config_id": "texas_solver_config_id",
  "max_cells": 6,
  "boards_per_cell": 2,
  "hands_per_cell": 2
}
```

This does not write to the database. It shows which missing cells would be targeted and returns sample generated spots.

### Create Missing Pack

```text
POST /mvp/coverage/create-missing-pack
```

Body:

```json
{
  "config_id": "texas_solver_config_id",
  "name": "MVP missing coverage pack",
  "max_cells": 6,
  "boards_per_cell": 2,
  "hands_per_cell": 2
}
```

This creates a spot pack for missing MVP cells. After that, create a batch from the pack and run the solver worker.

## Recommended Workflow

1. Run `GET /mvp/readiness`.
2. Run `GET /mvp/coverage`.
3. Preview missing coverage.
4. Create a missing coverage pack.
5. Create a batch for the pack.
6. Run the solver worker.
7. Re-check `/mvp/coverage`.

## Trust Rule

Coverage is not the same as exact advice. A cell becomes truly MVP-ready only when it has an exact-ready solution:

- `status=done`;
- real solver config;
- `quality_status=validated`;
- `ev_source=texas_solver_action_evs`.
