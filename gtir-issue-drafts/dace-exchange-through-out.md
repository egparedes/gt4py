# DaCe backend: a field operator with two results that is given its inputs as `out` computes wrong values

```python
@gtx.field_operator
def exchange(a: IField, b: IField) -> tuple[IField, IField]:
    return b + 1, a + 1


exchange(a, b, out=(a, b), offset_provider={})
```

With `a = [1, 2]` and `b = [3, 4]` the result should be `a = [4, 5]` and `b = [2, 3]`. DaCe, with and without optimizations, gives `b = [5, 6]`: it writes `a` before it computes `b`. There is no error. Embedded field execution, `roundtrip`, `gtir` and `gtfn` give the right values.

The operator is called directly, so the GTIR program has four parameters, of which two pairs are the same field. DaCe takes them as different fields. In a `@program` with only the parameters `a` and `b`, which exchanges them without arithmetic, DaCe gives the right values.

A single result, as in `f(a, out=a)`, works in the cases tried: each element is computed before it is written.

**Expected:** the right values (decision 14 of the definition), or an error when a field is passed as an input and as part of a tuple in `out`.

**Case:** `semantics/program_shared_memory_swap`. **Related:** `tuple-assignment-to-its-inputs`, a similar error on the other backends.
