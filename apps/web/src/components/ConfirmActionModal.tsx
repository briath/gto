import { useEffect, useMemo, useState } from "react";

export interface ConfirmActionCheck {
  label: string;
  status: "ok" | "warning" | "blocked";
  message?: string;
}

interface ConfirmActionModalProps {
  isOpen: boolean;
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel?: string;
  danger?: boolean;
  checks?: ConfirmActionCheck[];
  requireText?: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmActionModal({
  isOpen,
  title,
  message,
  confirmLabel,
  cancelLabel = "Cancel",
  danger = false,
  checks = [],
  requireText,
  onConfirm,
  onCancel,
}: ConfirmActionModalProps) {
  const [typed, setTyped] = useState("");
  const hasBlocked = checks.some((check) => check.status === "blocked");
  const textMatches = !requireText || typed === requireText;
  const canConfirm = !hasBlocked && textMatches;
  const checkCounts = useMemo(() => ({
    ok: checks.filter((check) => check.status === "ok").length,
    warning: checks.filter((check) => check.status === "warning").length,
    blocked: checks.filter((check) => check.status === "blocked").length,
  }), [checks]);

  useEffect(() => {
    if (isOpen) setTyped("");
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="modal-backdrop" role="presentation">
      <div className={`confirm-modal ${danger ? "danger-modal" : ""}`} role="dialog" aria-modal="true" aria-labelledby="confirm-action-title">
        <div className="panel-header">
          <h2 id="confirm-action-title">{title}</h2>
          <span className="muted">ok {checkCounts.ok} / warnings {checkCounts.warning} / blocked {checkCounts.blocked}</span>
        </div>
        <p className="muted">{message}</p>
        {checks.length > 0 && (
          <div className="confirm-check-list">
            {checks.map((check) => (
              <div className={`confirm-check confirm-check-${check.status}`} key={`${check.label}-${check.status}`}>
                <strong>{check.status}: {check.label}</strong>
                {check.message && <span>{check.message}</span>}
              </div>
            ))}
          </div>
        )}
        {requireText && (
          <label className="full-width-label">
            Type {requireText} to confirm
            <input value={typed} onChange={(event) => setTyped(event.target.value)} autoFocus />
          </label>
        )}
        <div className="button-row">
          <button className={danger ? "primary-button danger-confirm-button" : "primary-button"} type="button" disabled={!canConfirm} onClick={onConfirm}>
            {confirmLabel}
          </button>
          <button className="secondary-button" type="button" onClick={onCancel}>
            {cancelLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
