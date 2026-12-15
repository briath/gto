# Phase 41: KB Expansion Plan

Phase 41 adds controlled knowledge-base expansion instead of solving a larger scope blindly.

## New Expansion Scope

New scope:

- `kb_btn_bb_srp_flop_30bb_expansion_v1`

It keeps the same proven family:

- NLHE;
- heads-up;
- BTN vs BB;
- SRP flop;
- 30bb;
- chipEV;
- range profile `btn_vs_bb_srp_flop_default`;
- action line `flop_probe_check_to_ip`.

It expands board and hero coverage from the 24-spot starter build to a 54-spot candidate pack.

## Preview / Guard Endpoint

```http
POST /knowledge-base/expansion-preview
```

```json
{
  "scope_id": "kb_btn_bb_srp_flop_30bb_expansion_v1",
  "config_id": "texas_solver_4324bf9ea7fe79bb",
  "name": "Phase 41 BTN vs BB expansion 001"
}
```

The response reports:

- total generated spots;
- unique spot count;
- duplicate count inside preview;
- existing spot definitions;
- new spot definitions;
- solved, queued, running, failed, skipped counts;
- archived-only overlap;
- board and hero bucket distributions;
- sample new/existing spot ids;
- recommendation.

## Readiness Endpoint

```http
GET /knowledge-base/builds/{build_id}/readiness
```

Recommendations:

- `continue`: candidate is healthy; continue in chunks.
- `pause_and_debug`: failures, warnings, or missing EVs need attention.
- `archive_candidate`: build is archived.
- `ready_for_activation`: fully solved, validated, and EV-backed.

## Working DB Result

Preview for the real config produced:

- total spots: `54`;
- existing spot definitions: `24` before creating the expansion pack;
- new spot definitions: `30`;
- solved exact solutions: `24`;
- duplicate spot ids: `0`;
- recommendation: `create_candidate_build`.

Candidate build created:

- build id: `kb_8bc973f2432b4239`;
- pack id: `pack_76b86ce856e609146cee0dc1`;
- batch id: `7`;
- planned: `54`;
- skipped existing active: `24`;
- queued new: `30`.

Smoke-run:

- max items: `3`;
- solved: `3`;
- failed: `0`;
- quality after smoke: `validated: 27`, `unknown: 27`;
- EV source after smoke: `texas_solver_action_evs: 27`, `unknown: 27`;
- readiness: `continue`.

Real Answer was verified on a new expansion spot:

- source: `library`;
- solver: `texas_solver`;
- quality: `validated`;
- EV source: `texas_solver_action_evs`.

## Important Operational Note

The first smoke attempts intentionally caught two unsafe paths:

- running without real solver env fell back to fake output and was archived;
- running without Docker access failed and was archived.

Those failed candidates are useful diagnostics, not active data:

- `kb_06c5ecc56f0b4c6d`;
- `kb_dfc911cb458f4352`;
- `kb_0feea970aa7a47b5`.

The healthy candidate is:

- `kb_8bc973f2432b4239`.

## Next Step

Continue `kb_8bc973f2432b4239` in small chunks, for example:

```http
POST /knowledge-base/builds/kb_8bc973f2432b4239/run
```

```json
{
  "max_items": 5,
  "retry_failed": false,
  "stop_on_error": true
}
```

After every chunk, check readiness. Only consider activation when readiness returns `ready_for_activation`.
