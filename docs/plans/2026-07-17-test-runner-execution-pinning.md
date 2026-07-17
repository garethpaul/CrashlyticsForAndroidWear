# Test Runner Execution Pinning Plan

**Status:** Completed

**Goal:** Ensure every test runner invoked by `make check` is pinned so that it cannot be
silently replaced by a stub or stripped of its execution step while the gate still reports success.

**Architecture:** The Makefile is already pinned byte-for-byte by `expected_makefile`, so the
*invocation* of each runner cannot be removed. The gap was on the other side: five runners had no
content pin at all, so the invocation survived while the runner body could be emptied. Extend the
existing `require_sha256` runner idiom (already applied to the cold-start contract/mutation pair and
`test-check-baseline.sh`) to the remaining five runners, and extend `test-check-baseline.sh` with
hostile mutations that stub each runner and assert the baseline rejects it.

**Tech Stack:** POSIX shell, sha256 content pins, GNU Make

---

## Problem

`scripts/check-baseline.sh` asserted that these runners *exist*, are *executable*, and are *invoked
exactly once* by the Makefile — but never asserted anything about their *contents*:

- `scripts/test-data-layer-deadline.sh` (checked for `-x` and Makefile invocation only)
- `scripts/test-uncaught-handler-delegation.sh` (checked for `-x` and Makefile invocation only)
- `scripts/test-uncaught-handler-delegation-mutations.sh` (checked for `-x` and Makefile invocation only)
- `scripts/test-wear-node-discovery-status.sh` (existence only)
- `scripts/test-wear-node-discovery-status-mutations.sh` (existence only)

Replacing any of them with an executable `#!/bin/sh` / `exit 0` stub left `make check` at exit 0.

Two of these are mutual-oracle pairs: the contract test was caught *only* by its own mutation suite
re-invoking it, and the mutation suite was itself unpinned. Stubbing both halves of a pair collapsed
the oracle silently — `make check` stayed at exit 0 with the contract never running.

`scripts/test-data-layer-deadline.sh` was the strongest case: deleting only its
`java -cp "$BUILD_DIR" ...DataLayerDeadlineCheck` execution line, keeping the `javac` line, also
left the gate at exit 0. The deadline check compiled and was never run.

## Verification

Every claim above was established by probe against a green baseline (`make check`, exit 0), not by
reading the scripts. Each probe replaced a runner with a 17-byte `exit 0` stub (or deleted only the
exec line), ran the full gate, and recorded the exit status and the actual failure message.

After the fix, each probe is rejected by the new pin, and removing a pin is rejected by the
corresponding new hostile mutation in `scripts/test-check-baseline.sh`.

## Not covered

The Gradle `lint`/`check`/`tasks`/`build` legs self-skip without an Android SDK and were not
exercised locally. `scripts/check-baseline.sh` itself cannot be content-pinned from inside the gate
it implements; that remains structurally unverifiable from within `make check`.
