# Knowledge Base Maintenance

This file describes how to keep the local solution base safe as it grows.

## Current Primary Source

The current primary build is:

- `kb_8bc973f2432b4239`

It is the activated expansion build:

- `54/54` covered through solved + skipped existing active spots;
- `validated: 54`;
- `texas_solver_action_evs: 54`;
- `solver_source_distribution.real: 54`.

Previous primary:

- `kb_e24364c48ba9437d`

The previous primary remains non-archived for rollback/history.

## Archived Builds

The following builds are archived and excluded from default Real Answer selection when their solutions are not also present in an open build:

- `kb_fab686baf11f4a1c`: old diagnostic real build with missing EVs and partial overlap.
- `kb_ce32c7a8737141a5`: fake/demo build used for early pipeline testing.

Archiving does not delete rows from the database. It only marks the build with `is_archived=1` and `archived_at`.

## Check Inventory

Use:

```http
GET /knowledge-base/inventory
```

Important fields:

- `primary_build_id`: the preferred active real EV-backed build.
- `active_build_ids`: completed validated EV-backed builds.
- `archived_build_ids`: builds hidden from normal KB usage.
- `recommended_archive_build_ids`: demo/diagnostic builds that should be archived.
- `build_status_counts`: count of active/candidate/diagnostic/demo/archived builds.
- `warnings`: missing active build, multiple active builds, or unsafe sources.

## Archive A Build

```http
POST /knowledge-base/builds/{build_id}/archive
```

```json
{
  "force": false
}
```

Rules:

- Demo and diagnostic builds can be archived normally.
- The only active build cannot be archived unless `force=true`.
- Archived builds remain restorable.
- Archived-only solutions are ignored by Real Answer.
- A solution shared by both archived and open builds remains usable.

## Restore A Build

```http
POST /knowledge-base/builds/{build_id}/restore
```

Restoring clears `is_archived` and `archived_at`. After restore, check inventory again; the build may become `active`, `candidate`, `diagnostic`, or `demo` depending on its quality and source distributions.

## UI Flow

In the Knowledge Base panel:

1. Check `primary`, `active`, `archived`, and `archive suggested`.
2. Use `Archive` on demo/diagnostic builds.
3. Enable `Show archived` to inspect old builds.
4. Use `Restore` only when you intentionally want that build back in normal inventory.

## Before Growing The Base

Always check:

- there is exactly one primary build or an intentional set of active builds;
- old demo/diagnostic builds are archived;
- new chunks produce `quality_status=validated`;
- new chunks produce `ev_source=texas_solver_action_evs`;
- Real Answer returns `source=library` and `is_real_solver=true` for known active spots.

## Expansion Candidates

Phase 41 introduced candidate build `kb_8bc973f2432b4239`.

Use readiness before and after every run:

```http
GET /knowledge-base/builds/kb_8bc973f2432b4239/readiness
```

Current status:

- usage: `primary`;
- recommendation: `ready_for_activation`;
- solved new expansion spots: `30`;
- skipped existing active spots: `24`;
- remaining queued spots: `0`;
- validated spots: `54`;
- EV-backed spots: `54`.

Do not archive the current active build before activation planning is complete. Archive failed or fake smoke candidates so archived-only solutions do not pollute future runs.

## Rollback Primary

If needed, reactivate the starter build:

```http
POST /knowledge-base/builds/kb_e24364c48ba9437d/activate
```

Use `archive_previous=false` unless there is a confirmed quality issue in the expansion build.

Phase 45 adds a dedicated rollback endpoint:

```http
POST /knowledge-base/primary/rollback
```

```json
{
  "reason": "Manual rollback after audit warning"
}
```

Use this instead of manual reactivation when the current primary has a recorded previous primary.

## Expansion Gate

Before creating an expansion build, run:

```http
GET /knowledge-base/primary-audit
```

Expansion scopes are blocked when the primary audit is `broken`. The UI shows this as `Expansion gate: blocked`. Fix the audit or roll back before growing the base again.

Recent lifecycle events are available at:

```http
GET /knowledge-base/events?limit=20
```
