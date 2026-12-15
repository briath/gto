# Phase 43: KB Activation

Phase 43 activates the completed expansion build as the explicit primary knowledge-base source.

## Before

- Primary: `kb_e24364c48ba9437d`
- Coverage: 24 validated EV-backed starter spots
- Completed candidate: `kb_8bc973f2432b4239`
- Candidate readiness: `ready_for_activation`

## Implemented

- KB builds now have:
  - `is_primary`
  - `primary_at`
  - `activated_from_build_id`
- SQLite startup migration adds those columns to existing local databases.
- If no primary exists, migration selects the known starter build `kb_e24364c48ba9437d` when available.
- Added activation endpoint:

```http
POST /knowledge-base/builds/{build_id}/activate
```

```json
{
  "deactivate_previous": true,
  "archive_previous": false
}
```

Activation rules:

- archived builds cannot be activated;
- builds must have readiness `can_activate=true`;
- only one build may have `is_primary=1`;
- previous primary is deactivated but not archived by default.

## After

- Primary: `kb_8bc973f2432b4239`
- Previous primary: `kb_e24364c48ba9437d`
- Old starter remains non-archived and usable as a high-quality historical source.
- Archived diagnostic/demo builds remain archived.

Inventory now reports:

- `primary_build_id = kb_8bc973f2432b4239`
- `previous_primary_build_ids = [kb_e24364c48ba9437d]`
- no warnings

## Real Answer

Real Answer now prioritizes solutions that belong to the explicit primary build before non-primary builds, while still ignoring archived-only solutions.

Verified:

- starter spot still returns `source=library`, `solver_kind=texas_solver`, `quality_status=validated`, `ev_source=texas_solver_action_evs`;
- new expansion spot returns the same real EV-backed source fields.

## Rollback

To roll back to the starter build:

```http
POST /knowledge-base/builds/kb_e24364c48ba9437d/activate
```

```json
{
  "deactivate_previous": true,
  "archive_previous": false
}
```

Do not archive `kb_8bc973f2432b4239` unless there is a confirmed quality issue.
