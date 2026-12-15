# Phase 66: Candidate Plan Queue Audit Token

Goal: require a fresh audit approval before dangerous candidate plan queue bulk actions.

## Token Flow

1. Load the candidate plan queue.
2. Run audit for the intended action.
3. If audit is not blocked, the response includes an `audit_token`.
4. Pass the token to `promote_ready` or `run_promoted_smoke`.
5. The token is consumed.
6. If the queue changes, run audit again.

## Rules

- `preview_ready` does not require a token because it is a dry run.
- `promote_ready` requires a token.
- `run_promoted_smoke` requires a token.
- Tokens expire after 15 minutes.
- Tokens are one-time use.
- Phase 66 initially introduced token enforcement with an in-memory MVP registry.
- Phase 67 stores audit approvals in the database, so tokens survive API process restart as long as the DB survives.

## Validation

The API validates:

- token exists;
- token is not expired;
- action matches;
- config id matches;
- requested limit is not greater than audited limit;
- include-promoted flag is compatible;
- audit was not blocked;
- candidate plan queue fingerprint has not changed.

## Why This Matters

Audit is now more than UI guidance. Bulk promote and bulk smoke actions must prove they were checked against a recent queue snapshot before they can run.
