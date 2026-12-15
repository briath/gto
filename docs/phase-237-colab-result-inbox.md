# Phase 237: Colab Result Inbox

Downloaded off-table TexasSolver result files can be imported together:

```powershell
python scripts/ingest_colab_result_inbox.py
```

The command scans `remote_io/*.result.json`, applies the existing exporter
revision guard, imports each valid file idempotently, and archives accepted
results by bundle ID. Rejected files are reported without preventing valid
files from being processed.
