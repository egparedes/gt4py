# `gtfn` writes outside the domain of an assignment

```python
@gtx.field_operator
def g(a: IField, c: bool) -> IField:
    s = a + 1
    t = s * s
    return t(I - 1) + t if c else t


@gtx.program
def pg(a: IField, c: bool, out: IField):
    g(a, c, out=out, domain={I: (2, 4)})
```

With `a = [1, 2, 3, 4, 5]`, `c = False` and zeros in `out`, `gtfn` and `roundtrip.with_temporaries` give `out = [0, 9, 16, 25, 0]`. Element 1 is outside the domain and should stay 0. There is no error. A scan in the place of `t` gives the same. `roundtrip`, `gtir` and DaCe compute `[0, 0, 16, 25, 0]`.

If `out` has no element there, the program writes to memory outside of the field. I saw this in a test with elements around the field.

**Cause.** `create_global_tmps` turns the condition into an `IfStmt` with one assignment for each branch. `_populate_and_homogenize_domains` (`transforms/global_tmps.py`) then replaces the domain of each assignment by the domain that is inferred for its expression. In the second branch the expression is only the name of the temporary, which is computed on `[1, 4[` because the other branch needs element 1:

```text
if (c) { out @ c⟨ I: [2, 4[ ⟩ ← ... } else { out @ c⟨ I: [1, 4[ ⟩ ← __tmp_0; }
```

For a scan with a tuple result this also causes the `gtfn` part of `scan-elements-on-different-domains`: `{b, c} @ {[0, 3[, [1, 3[}` becomes `{b, c} @ [0, 3[`.

The same happens for a `concat_where` if one of its branches needs a temporary: the assignment to the temporary of the result gets a larger domain and then reads another temporary where it has no value. The result was still right in the case that I ran.

**Expected:** an assignment keeps its own domain.

**Cases:** `semantics/set_at_if_branches`, `semantics/demand_two_field_branches`, `semantics/scan_start_two_elements`, `semantics/concat_where_tuple_temporary`. The check of the passes fails on them at `global_tmps`.
