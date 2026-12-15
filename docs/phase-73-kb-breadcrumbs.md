# Phase 73 - KB Breadcrumbs and Return Context

Phase 73 adds navigation context across knowledge-base investigation pages.

## Why This Matters

After Phase 72, audit approval detail can link to candidates and builds. Phase 73 keeps the investigation chain visible so an operator can move through:

```text
Approval -> Candidate -> Build
```

without losing the original approval context.

## Implemented

- Shared `KbBreadcrumbs` component.
- Shared KB link helpers in `apps/web/src/utils/kbLinks.ts`.
- Helper links:
  - `kbAuditApprovalHref(token)`;
  - `kbCandidateHref(candidateId, fromApproval)`;
  - `kbBuildHref(buildId, { fromApproval, fromCandidate })`;
  - `shortKbId(value)`.
- Audit approval detail passes `fromApproval` into candidate/build links.
- Candidate detail reads `fromApproval` from query params.
- Candidate detail forwards `fromApproval` and `fromCandidate` into promoted build links.
- Build detail reads `fromApproval` and `fromCandidate` from query params.
- Breadcrumbs appear on:
  - audit approval detail;
  - branch candidate detail;
  - knowledge-base build detail.
- Contextual back links use the available query context.

## URL Context

Candidate from approval:

```text
/kb/branch-candidates/{candidateId}?fromApproval={token}
```

Build from approval:

```text
/kb/builds/{buildId}?fromApproval={token}
```

Build from candidate inside an approval investigation:

```text
/kb/builds/{buildId}?fromApproval={token}&fromCandidate={candidateId}
```

## Operator Workflow

1. Open an audit approval detail page.
2. Click a changed candidate from the queue diff.
3. Use breadcrumbs to confirm the candidate belongs to the original approval investigation.
4. Open the promoted build.
5. Use breadcrumbs/back link to return to candidate or approval context.

## Still Not Supported

- Full `react-router` route tree.
- Browser history restoration beyond normal anchor navigation.
- Breadcrumbs for every non-KB app page.
- Persisted investigation sessions.
