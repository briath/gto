# Phase 67: Persistent Audit Approvals

Goal: store candidate plan queue audit approvals in the database instead of process memory.

## Table

`knowledge_base_candidate_audit_approvals`

Fields include:

- `token`;
- `config_id`;
- `intended_action`;
- `include_promoted`;
- `include_rejected`;
- `limit`;
- `status`;
- `can_run_bulk`;
- `queue_fingerprint`;
- `candidate_ids_json`;
- `check_statuses_json`;
- `used_at`;
- `expires_at`;
- `created_at`.

## Validation

Dangerous bulk actions validate the token against the DB approval row:

- approval exists;
- `used_at` is empty;
- `expires_at` is in the future;
- action/config/include flags match;
- requested limit does not exceed audited limit;
- approval status is not blocked;
- queue fingerprint still matches.

If validation succeeds, the approval is marked used before the bulk action executes.

## Operational Notes

- Tokens survive API process restart as long as the SQLite database survives.
- Tokens remain one-time use.
- Tokens still expire after 15 minutes.
- `preview_ready` remains token-free because it is a dry run.

## Why This Matters

Persistent approvals make the audit gate production-shaped. The system can now trace which audit authorized a dangerous bulk action, and validation no longer depends on a single Python process keeping token state in memory.
