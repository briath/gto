# Phase 239: Complete Colab Lane Guard

Parallel off-table rollover now verifies every lane before importing it and
reserving more work. The downloaded result must:

- belong to the expected bundle ID;
- contain exactly one result for every reserved task;
- contain no duplicate task IDs;
- contain the same task ID set as the exported lane bundle.

This prevents an interrupted or mismatched Colab download from being treated
as a complete cloud wave.
