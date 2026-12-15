# Phase 74 - Editable Candidate Detail

Phase 74 turns the branch candidate detail page into an operator workspace.

## Why This Matters

After Phase 72 and Phase 73, operators can navigate from an audit approval diff to a candidate and then to a build. Phase 74 lets them fix the candidate directly from that page instead of returning to the main Analyzer panel.

## Implemented

- Candidate detail can edit metadata:
  - status;
  - priority;
  - reason.
- Candidate detail can edit promotion plan:
  - preset;
  - overrides JSON;
  - notes.
- Overrides JSON is validated on the frontend before API calls.
- Candidate detail can load solver configs and promotion presets.
- Candidate detail can run promotion preview.
- Candidate detail can promote a candidate.
- Promote result links to the created or existing build.
- Existing operations remain available:
  - load build status;
  - inspect failures;
  - activation decision;
  - run smoke;
  - run chunk.
- Candidate data refreshes after metadata save, plan save, preview/promote, and build operations.

## API Used

```http
PATCH /knowledge-base/branch-candidates/{candidate_id}
POST /knowledge-base/branch-candidates/{candidate_id}/promotion-plan
POST /knowledge-base/branch-candidates/{candidate_id}/promotion-preview
POST /knowledge-base/branch-candidates/{candidate_id}/promote
GET /spot-library/configs
GET /knowledge-base/branch-candidate-promotion-presets
```

## Operator Workflow

1. Open an approval diff.
2. Click a changed candidate.
3. Adjust status/priority if needed.
4. Save or repair the promotion plan.
5. Preview promotion with the selected solver config.
6. Promote candidate.
7. Open the promoted build and continue solve/readiness work.

## Still Not Supported

- Full visual form for every override field.
- Config context passed from approval into candidate URL.
- Plan templates beyond the current promotion presets.
- Confirmation modal before promote.
