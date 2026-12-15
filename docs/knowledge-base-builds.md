# Knowledge Base Builds

Knowledge base builds are managed runs for filling the solution library with precomputed solver answers.

## List Scopes

```http
GET /knowledge-base/scopes
```

## Create Build

```http
POST /knowledge-base/builds
```

```json
{
  "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
  "config_id": "fake_external_solver_...",
  "name": "First BTN vs BB flop KB"
}
```

Create build does:

1. Loads the predefined scope.
2. Creates a spot pack.
3. Creates a batch solve from the pack.
4. Stores a `knowledge_base_builds` row.
5. Calculates initial coverage.

## Run Build

```http
POST /knowledge-base/builds/{build_id}/run
```

```json
{
  "max_items": 5,
  "retry_failed": false,
  "stop_on_error": false
}
```

The run endpoint processes the linked batch and refreshes coverage.

## Why This Helps Real Answer

Every solved batch item creates a `solution_record`. Real Answer can then return:

- `library` for exact matches;
- `similar_library` for nearby matches.

With fake solver this is demo data. With a real solver this becomes the actual answer base.
