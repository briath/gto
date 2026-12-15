# Phase 166 - Compact Decision Endpoint

Goal: expose the practical answer contract over HTTP.

Implemented:

- Added `POST /decision/from-json/compact`.
- The endpoint accepts the same JSON as `/decision/from-json`.
- It returns the compact answer contract without heavy nested debug fields.
- Added endpoint regression test.

Use this endpoint for:

- local bots;
- scripts;
- future UI;
- any workflow where the user sends a table-state JSON and expects a short decision answer.
