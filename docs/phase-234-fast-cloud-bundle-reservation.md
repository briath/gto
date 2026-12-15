# Phase 234: Fast Cloud Bundle Reservation

Large remote bundle exports now refresh batch counters once after all tasks are
reserved. Individual task claims remain committed and non-overlapping, but
future six-hour parallel plans no longer recalculate the entire batch after
every spot.
