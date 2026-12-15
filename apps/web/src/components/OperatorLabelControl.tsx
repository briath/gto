import { useState } from "react";

import { normalizeOperatorLabel, setOperatorLabel } from "../utils/operator";

export function OperatorLabelControl({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  const [draft, setDraft] = useState(value);

  function save(nextValue = draft) {
    const normalized = normalizeOperatorLabel(nextValue);
    setDraft(normalized);
    setOperatorLabel(normalized);
    onChange(normalized);
  }

  return (
    <label className="operator-label-control">
      Operator
      <span className="operator-label-row">
        <input
          value={draft}
          onBlur={() => save()}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") save();
          }}
        />
        <button className="secondary-button" type="button" onClick={() => save()}>
          Save
        </button>
      </span>
    </label>
  );
}
