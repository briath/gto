# Phase 44: Primary Audit And Build Compare

Phase 44 adds a post-activation safety check for the active knowledge base.

## Goal

After activating a larger KB build, we need to verify that it is really safe to use as the main Real Answer source:

- there is exactly one explicit primary build;
- the primary build is not archived;
- it is fully covered, validated, and EV-backed;
- it did not lose coverage compared with the previous primary;
- Real Answer can retrieve sample answers from the primary/previous builds.

## API

Run a primary audit:

```http
GET /knowledge-base/primary-audit
```

The response includes:

- `status`: `healthy`, `warning`, or `broken`;
- `checks`: named audit checks;
- `compare_to_previous`: build comparison against the previous primary when present;
- `sample_real_answer_results`: exact-library sample checks.

Compare any two builds:

```http
GET /knowledge-base/builds/{build_id}/compare?other_build_id={other_build_id}
```

Useful recommendations:

- `primary_superset`: left build covers all right-build spots and adds more;
- `primary_equivalent`: same coverage;
- `primary_missing_coverage`: left build misses spots present in the right build;
- `pause_and_debug`: left build has failures, warnings, or missing EV.

## Current Local Result

Expected healthy local state:

- primary: `kb_8bc973f2432b4239`;
- previous primary: `kb_e24364c48ba9437d`;
- comparison: primary is a superset;
- shared spots: `24`;
- primary-only spots: `30`;
- previous-only spots: `0`;
- primary EV-backed spots: `54`.

## UI

The Knowledge Base panel now has:

- `Аудит primary`;
- `Сравнить с previous`;
- audit status/check summary;
- build comparison summary.

Use these controls after every activation and before planning the next expansion.
