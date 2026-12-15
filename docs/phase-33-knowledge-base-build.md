# Phase 33: Knowledge Base Build

Phase 33 adds the first managed pipeline for building a solver-backed knowledge base.

## Pipeline

```text
KB scope -> spot pack -> batch solve -> solution records -> coverage -> Real Answer
```

## Backend

New modules:

- `app.core.kb_scopes`
- `app.core.kb_coverage`

New table:

- `knowledge_base_builds`

New endpoints:

```http
GET /knowledge-base/scopes
POST /knowledge-base/builds
GET /knowledge-base/builds
GET /knowledge-base/builds/{build_id}
POST /knowledge-base/builds/{build_id}/run
```

## Starter Scope

```text
kb_btn_bb_srp_flop_30bb_v1
```

This scope covers a small BTN vs BB single-raised-pot flop area at 30bb.

## Coverage

Coverage tracks:

- planned spots;
- solved spots;
- failed spots;
- skipped spots;
- solved percent;
- board texture distribution;
- hero bucket distribution;
- action line distribution;
- range profile distribution;
- quality status distribution.

## Frontend

New panel:

```text
KnowledgeBasePanel
```

It can create a KB build from a predefined scope, run a limited number of batch items, and show coverage/status.

## Important

This phase does not train a neural model. It precomputes and stores solver/library answers.
