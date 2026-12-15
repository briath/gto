# Phase 224: Fast Runtime-Health Inventory

Operator health checks no longer regenerate thousands of Pydantic seed
situations or perform one solution lookup per pack item.

- Generated-pack size is estimated from deterministic config dimensions.
- Saved solution metadata is loaded with one bulk SQL query per pack.
- `real_count` now counts only completed real-solver rows, excluding preserved
  stale audit records.

This keeps `/knowledge-base/runtime-health` useful while the persistent exact
library grows.
