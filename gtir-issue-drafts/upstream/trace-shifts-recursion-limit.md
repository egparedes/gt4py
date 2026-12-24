# [next] `TraceShifts.trace_stencil` leaves the recursion limit at 100000000 if it raises

`trace_stencil` in `iterator/transforms/trace_shifts.py` calls `sys.setrecursionlimit(100000000)`, traces the stencil and restores the old limit, without `try`/`finally`. If the tracing raises, for example on an ill-typed stencil, the whole process keeps the new limit. A runaway recursion then uses up the memory instead of raising a `RecursionError`, and `ProcessRunner` passes the limit on to its workers.

This stopped CI runners twice, when a test that makes the tracing fail ran in the same process before `test_process_runner_propagates_recursion_limit`, which recurses up to the current limit.

**Expected:** the limit is restored in a `finally`.

Seen on `main` at `bef1a72e6`.

🤖 Written by an agent on my behalf.
