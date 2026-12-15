# Phase 251: Colab Enterprise Automation Path

Google Colab Enterprise is the supported path when off-table exact-solver notebooks must start without manually opening browser sessions.

## What Enterprise Adds

Colab Enterprise notebook executions can be scheduled through Google Cloud. A scheduled run uses a service account and writes the executed notebook output into Cloud Storage.

## Required Cloud Inputs

Before provisioning this path, choose:

- Google Cloud project ID;
- billing-enabled project;
- region;
- Cloud Storage bucket;
- service account;
- Secret Manager or other approved storage for any future credentials;
- runtime CPU and memory sizing;
- execution cadence and budget limits.

## Intended PokerBOT Design

1. Upload the secret-free PokerBOT worker package and revision-guarded bundle inputs to Cloud Storage.
2. Start one scheduled notebook execution per lane or submit equivalent notebook jobs.
3. Write result JSON files into a dedicated Cloud Storage result prefix.
4. Pull results into local `remote_io` or ingest them from a controlled service.
5. Keep the existing result validation, bundle-ID guard, exporter-revision guard, archival, and PostgreSQL import pipeline.

## Current State

The standard Drive queue is implemented in Phase 250. Cloud resource provisioning is intentionally deferred until the project ID, region, service account, bucket, and budget policy are selected. This avoids creating unmanaged paid resources.

## Official References

- Colab FAQ: <https://research.google.com/colaboratory/faq.html>
- Colab Enterprise runtimes: <https://cloud.google.com/colab/docs/runtimes>
- Colab Enterprise notebook schedules: <https://cloud.google.com/colab/docs/create-schedule>
