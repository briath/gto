const OPERATOR_STORAGE_KEY = "pokerbot.operatorLabel";
const DEFAULT_OPERATOR_LABEL = "local_operator";

export function normalizeOperatorLabel(value: string): string {
  const trimmed = value.trim();
  return (trimmed || DEFAULT_OPERATOR_LABEL).slice(0, 80);
}

export function getOperatorLabel(): string {
  try {
    return normalizeOperatorLabel(window.localStorage.getItem(OPERATOR_STORAGE_KEY) ?? DEFAULT_OPERATOR_LABEL);
  } catch {
    return DEFAULT_OPERATOR_LABEL;
  }
}

export function setOperatorLabel(value: string): void {
  try {
    window.localStorage.setItem(OPERATOR_STORAGE_KEY, normalizeOperatorLabel(value));
  } catch {
    // Ignore storage failures; the current UI state still carries the label.
  }
}
