# Exchanging two fields in one statement gives wrong results

```python
@gtx.field_operator
def swap(a: IField, b: IField) -> tuple[IField, IField]:
    return b, a


@gtx.program
def p(a: IField, b: IField):
    swap(a, b, out=(a, b))
```

With `a = [1, 2]` and `b = [3, 4]` both fields are `[3, 4]` afterwards. This happens without a backend (embedded) and on `roundtrip`, `gtir` and `gtfn`, without any error. On DaCe the result is right. If the operator is called directly, as in `swap(a, b, out=(a, b))`, both fields are `[3, 4]` on DaCe too.

The program becomes `{a, b} @ {…} ← {b, a}`, and the elements are assigned one after the other. The first assignment overwrites `a` before the second reads it. In embedded execution this is `_tuple_assign_field` in `embedded/operators.py`: `source[domain]` is a view, not a copy. With arithmetic in the operator (`return b + 1.0, a + 1.0`) the results of the program are right. If the operator is called directly, DaCe is wrong, see `dace-exchange-through-out`.

In GTIR, `roundtrip` and `gtfn` give the right result if both elements have the same literal domain, because the two assignments are then one stencil. With different domains, or with the domains that the frontend writes, they are not.

On `gtfn` with different domains, `create_global_tmps` causes it: it splits the assignment into one statement for each domain, and the second one reads what the first one wrote.

**Expected:** all elements of the right-hand side are evaluated before the first one is written. Each point reads only itself, which decision D2 of the definition allows. If this is not wanted, the frontend and the type inference should reject the program.

**Cases:** `semantics/set_at_overlap_swap`, `semantics/set_at_overlap_swap_domains`.
