# feat[next]: floating-point operations in source order on compiled backends

Implements rule 6 of ADR `XXXB` (`num-float-source-order` in the reference)
for the compiled and tracing backends, or documents each backend's deviation
(decision Q8 of the plan).

## Context

The reference states that each floating-point `+`, `-`, `*` and `/` is one IEEE
754 operation, evaluated in source order. Embedded NumPy evaluates one
operator at a time, but nothing tests it bit-exactly. On the other backends:

- DaCe compiles with `-O3 -march=native` and explicitly without fast-math, but
  sets no contraction flag
  (`src/gt4py/next/program_processors/runners/dace/workflow/common.py:111-133`).
- `gtfn` sets no floating-point flags of its own and uses the CMake build type
  (`src/gt4py/next/otf/compilation/build_systems/cmake_lists.py`).
- Compiler defaults may then contract `a * b + c` into a fused multiply-add
  (GCC for GNU dialects, nvcc's `--fmad=true`). This comes from the
  compilers' documentation and was not checked here.
- `jax_jit` and `torch_compile` may fuse operations.

## Expected

For each compiled and tracing backend, either a flag that disables
contraction (`-ffp-contract=off`, `--fmad=false`), or a documented deviation
in the reference, with an opt-in strict mode later. Phase 4 of the plan adds
the bit-exact value cases that check it.
