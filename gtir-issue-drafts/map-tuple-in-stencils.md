# `map_tuple` in a stencil fails in `TraceShifts`

`as_fieldop(λ(i) → map_tuple(λ(x) → x + 1)({·i, 5}), domain)(a)` fails with `ValueError: Undefined symbol map_tuple` (`transforms/trace_shifts.py:295`), in the type inference as well as on `roundtrip`, `gtir` and `gtfn`. `map_tuple` is a builtin with a typing rule, but `TraceShifts` has no case for it.

**Expected:** the program compiles, or the type inference says that `map_tuple` is not allowed in a stencil.

**Case:** `semantics/map_tuple_scalars`.
