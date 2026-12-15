# Phase 72 - Knowledge Base Deep Links

Phase 72 turns audit approval detail into an investigation hub with direct links to candidates and builds.

## Routes

```text
/kb/branch-candidates/:candidateId
/kb/builds/:buildId
```

The lightweight router in `App.tsx` maps these routes to dedicated detail pages.

## API Used

Candidate detail uses:

```http
GET /knowledge-base/branch-candidates/{candidate_id}
GET /knowledge-base/branch-candidates/{candidate_id}/build-status
GET /knowledge-base/branch-candidates/{candidate_id}/failures
GET /knowledge-base/branch-candidates/{candidate_id}/activation-decision
POST /knowledge-base/branch-candidates/{candidate_id}/build-run
```

Build detail uses:

```http
GET /knowledge-base/builds/{build_id}
GET /knowledge-base/builds/{build_id}/readiness
GET /knowledge-base/builds/{build_id}/activation-decision
POST /knowledge-base/builds/{build_id}/run
```

## Implemented

- Candidate IDs in audit detail link to candidate detail.
- Build IDs in audit detail link to build detail.
- Candidate IDs in queue diff link to candidate detail.
- Build IDs in queue diff and event timeline link to build detail.
- Approval history inline preview links candidate IDs and exposes `Open detail`.
- Candidate detail page shows:
  - candidate summary;
  - promotion plan fields;
  - promoted build link;
  - build status;
  - failures;
  - activation decision;
  - smoke/chunk run actions.
- Build detail page shows:
  - build summary;
  - coverage;
  - readiness;
  - activation decision;
  - smoke/chunk run actions.

## Operator Workflow

1. Open an audit approval detail page.
2. Inspect `queue_changed` and queue diff.
3. Click a changed candidate ID.
4. Review candidate plan/status and load build status.
5. If a promoted build exists, open the build detail page.
6. Check readiness/coverage before continuing solve or activation work.

## Still Not Supported

- Full react-router navigation.
- Breadcrumb state across pages.
- Editable promotion plan on the candidate detail page.
- Rich build failure drill-down by individual spot.
