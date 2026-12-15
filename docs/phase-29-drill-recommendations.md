# Phase 29: Drill Recommendations

Phase 29 turns review analytics into a concrete training queue.

## Why

The review queue answers: "what marks exist and what is due now?"

Drill recommendations answer: "what should I train first today, and why?"

## Backend

New endpoint:

```http
POST /study-review/drills/recommendations
```

The endpoint reads study marks, review action events, and pack context. It returns a prioritized list of spots with a human-readable reason.

Priority currently uses:

- mark type weight: `mistake` > `hard` > `review` > `favorite`;
- current status: open and due spots go higher;
- review history: zero-review spots and recent `again` actions go higher;
- leak groups: spots in top street/action-line/range-profile groups receive a bonus;
- archived marks are always excluded;
- done marks are excluded unless `include_done` is true.

## Frontend

New panel:

```text
DrillRecommendationsPanel
```

It supports:

- period selection;
- mark type filters;
- street filters;
- session limit;
- optional inclusion of done marks;
- reason summary;
- drill queue with score, reason, board/hero cards, action line, range profile, and detail opening.

## Still Not Supported

- Real quiz mode.
- EV-loss weighted leak scoring.
- Automatic generation of new solver jobs for weak groups.
- AI coach explanations for why the user likely made the mistake.
