# DaCe backend: a domain whose end is before its start overwrites memory outside the domain

```python
@gtx.field_operator
def copy(a: IField) -> IField:
    return a


@gtx.program
def p(a: IField, out: IField, s: int32, e: int32):
    copy(a, out=out, domain={I: (s, e)})
```

With `s = 3` and `e = 1` the program should write nothing. `run_dace_cpu` and `run_dace_cpu_noopt` overwrite every element of `out` except those from 1 to 2, without any error. With `out` as a view into a larger buffer, the elements around the field were overwritten too, on both sides. The compiled library calls `memcpy(&out[s], &a[s], (e - s) * sizeof(int))`, and the negative size becomes a number of about 2⁶⁴ bytes. This is undefined behaviour in C++, so a crash is equally possible.

With an operator that computes (`return a + 100`), the optimized backend writes nothing, and `run_dace_cpu_noopt` writes values from uninitialized memory.

With literal bounds, as in `out @ c⟨ IDimₕ: [3, 1[ ⟩ ← a`, the compilation fails: `InvalidSDFGEdgeError: subset of an AccessNode to AccessNode Memlet contains a negative size; the size was [-2]`. A range like `[2, 2[` works in both forms. Without a backend, and on `roundtrip`, `gtir` and `gtfn`, a reversed run-time range writes nothing.

**Expected:** an empty domain (decision D9 of the definition).

**Cases:** `semantics/domain_reversed`, `semantics/domain_reversed_as_fieldop`, both with literal bounds. There is none with run-time bounds, because it would overwrite memory of the process that runs the tests; add one with the fix.
