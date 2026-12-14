# Assessment Runner Security

## Current state (2026-12-13)

Candidate code execution is **disabled**. `shared/coding/sandbox.py` returns
`status: "unavailable"` unless `CODE_EXECUTION_ENABLED=true` **and** the process
is not production. Even then it uses a host `subprocess`, which is not an
isolation boundary.

Known deficiencies of that path:

- Runs as the API user; no non-root enforcement.
- Filesystem is the candidate-writable temp dir plus any path the process can read.
- No network namespace or egress block.
- No memory/CPU/process quotas; only a wall-clock timeout.
- No artifact capture other than stdout/stderr.
- No container image pinning.

## Required properties before enabling execution

1. Independent execution host (managed runner, Firecracker/gVisor microVM, or a
   dedicated sandbox cluster). Never the API host.
2. Non-root, read-only root filesystem, ephemeral writable layer.
3. No network by default. Allowlist only when a task needs it, with logging.
4. No secrets, no host mounts, no Docker socket.
5. CPU, memory, process count, disk and output-size limits; hard wall-clock kill.
6. Deterministic hidden tests that are never shipped to the candidate.
7. Results sanitized: no host paths, no environment variables, no test source.
8. Idempotent submission handling and cleanup of every artifact.
9. Restart safety: a session survives worker restarts through durable state.
10. Recorded pass/fail evidence for known-good and known-bad submissions.

## Exit criteria

- A negative test shows a program cannot read candidate-adjacent files, open a
  socket, fork beyond the limit, or persist after the run.
- A positive test on a pinned image returns the expected test results.
- Load test shows cleanup holds under concurrent sessions.

Until all of these pass, `ASSESS-003` stays `blocked` and the UI must show
"execution unavailable" with no score.
