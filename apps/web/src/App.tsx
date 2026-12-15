import { AnalyzerPage } from "./pages/AnalyzerPage";
import { AuditApprovalDetailPage } from "./pages/AuditApprovalDetailPage";
import { BranchCandidateDetailPage } from "./pages/BranchCandidateDetailPage";
import { CaptureCalibrationPage } from "./pages/CaptureCalibrationPage";
import { DecisionAdvisorPage } from "./pages/DecisionAdvisorPage";
import { KnowledgeBaseBuildDetailPage } from "./pages/KnowledgeBaseBuildDetailPage";
import { ManualActionEventsPage } from "./pages/ManualActionEventsPage";
import { MvpDashboardPage } from "./pages/MvpDashboardPage";

export function App() {
  if (window.location.pathname === "/kb/decision-advisor") {
    return <DecisionAdvisorPage />;
  }
  if (window.location.pathname === "/kb/capture-calibration") {
    return <CaptureCalibrationPage />;
  }
  if (window.location.pathname === "/kb/manual-events") {
    return <ManualActionEventsPage />;
  }
  if (window.location.pathname === "/kb/mvp-dashboard") {
    return <MvpDashboardPage />;
  }
  const auditApprovalMatch = window.location.pathname.match(/^\/kb\/audit-approvals\/([^/]+)$/);
  if (auditApprovalMatch) {
    return <AuditApprovalDetailPage token={decodeURIComponent(auditApprovalMatch[1])} />;
  }
  const branchCandidateMatch = window.location.pathname.match(/^\/kb\/branch-candidates\/([^/]+)$/);
  if (branchCandidateMatch) {
    return <BranchCandidateDetailPage candidateId={decodeURIComponent(branchCandidateMatch[1])} />;
  }
  const buildMatch = window.location.pathname.match(/^\/kb\/builds\/([^/]+)$/);
  if (buildMatch) {
    return <KnowledgeBaseBuildDetailPage buildId={decodeURIComponent(buildMatch[1])} />;
  }
  return <AnalyzerPage />;
}
