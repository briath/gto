export function kbAuditApprovalHref(token: string): string {
  return `/kb/audit-approvals/${encodeURIComponent(token)}`;
}

export function kbCandidateHref(candidateId: string, fromApproval?: string | null): string {
  const params = new URLSearchParams();
  if (fromApproval) params.set("fromApproval", fromApproval);
  const query = params.toString();
  return `/kb/branch-candidates/${encodeURIComponent(candidateId)}${query ? `?${query}` : ""}`;
}

export function kbBuildHref(buildId: string, context: { fromApproval?: string | null; fromCandidate?: string | null } = {}): string {
  const params = new URLSearchParams();
  if (context.fromApproval) params.set("fromApproval", context.fromApproval);
  if (context.fromCandidate) params.set("fromCandidate", context.fromCandidate);
  const query = params.toString();
  return `/kb/builds/${encodeURIComponent(buildId)}${query ? `?${query}` : ""}`;
}

export function shortKbId(value: string): string {
  if (value.length <= 18) return value;
  return `${value.slice(0, 8)}...${value.slice(-6)}`;
}
