# Phase 253: Active Drive Colab Round 03

Phase 253 prepares the next off-table cloud-assisted exact-solver wave after recovering two abandoned Colab lanes.

## Recovery

- Local PostgreSQL remained healthy after the computer shutdown.
- Local TexasSolver resumed and continued adding validated real-EV rows.
- Two expired Round 02 lanes were released manually: 81 tasks each.
- Phase 252 now reclaims equivalent expired leases automatically through the inbox monitor.

## New Parallel Wave

Plan:

```text
remote_io/colab_drive_2h_round03.plan.json
```

Drive upload folder:

```text
remote_io/colab_drive_2h_round03_staging
```

The wave contains four non-overlapping revision-guarded lanes:

| Lane | Batch | Tasks | Workers | Estimated Hours |
| --- | ---: | ---: | ---: | ---: |
| `colab_drive_2h_round03_lane01_batch5` | 5 | 81 | 2 | 1.69 |
| `colab_drive_2h_round03_lane02_batch6` | 6 | 81 | 2 | 1.69 |
| `colab_drive_2h_round03_lane03_batch7` | 7 | 81 | 2 | 1.69 |
| `colab_drive_2h_round03_lane04_batch8` | 8 | 81 | 2 | 1.69 |

Total reserved cloud work: 324 exact solutions.

## Operator Handoff

1. Upload the contents of `remote_io/colab_drive_2h_round03_staging` into `MyDrive/PokerBOT/remote_io`.
2. Open all four generated `.drive.ipynb` notebooks from the uploaded `notebooks` folder in separate Colab runtimes.
3. Run all cells once in each notebook.
4. Returned JSON results will appear in the Drive `results` folder and can be copied into local `remote_io`.

When Google Drive for desktop is installed, Phase 250 scripts automate the upload and result-copy portions as well.
