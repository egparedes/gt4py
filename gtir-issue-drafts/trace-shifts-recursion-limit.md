# `TraceShifts.trace_stencil` leaves the recursion limit at 100000000 if it raises

`trace_stencil` in `transforms/trace_shifts.py` calls `sys.setrecursionlimit(100000000)`, traces the stencil and then restores the old limit, without `try`/`finally`. If the tracing raises, for example on an ill-typed stencil, the limit of the whole process stays at 100000000. A runaway recursion then uses up the memory instead of raising `RecursionError`, and `ProcessRunner` passes the limit on to its workers.

To reproduce, run in one process a type inference that fails while tracing (the suite's case `types/lift_not_a_function`, without its fixture `restore_recursion_limit`) and then `test_process_runner_propagates_recursion_limit`, which recurses to the current limit plus 1000. Limit the memory first: without a limit this brought down the CI runners, twice, on Python 3.12 and 3.14.

**Expected:** the limit is restored in a `finally`. **Cases:** `types/lift_value_argument`, `types/lift_not_a_function`, `types/as_fieldop_not_a_stencil`, `types/neighbors_value`. They pass as they are; `restore_recursion_limit` in `unit_tests/iterator_tests/conftest.py` can go once this is fixed.
