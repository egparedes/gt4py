# A computed argument that is not read makes the domain inference fail

```python
@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def sc(s: int32, x: int32, y: int32) -> int32:
    return s + x


@gtx.field_operator
def unread(a: KField, b: KField) -> KField:
    return sc(a, b * 2)
```

This fails on all four backends with `ValueError: 'target_domain' cannot be 'NEVER'` (`transforms/infer_domain.py`). The same happens for one element of a tuple argument: `sc((a, b * 2))` with a scan that only reads `t[0]`. If the argument is a parameter of the operator, as in `sc(a, b)`, it works.

**Cause.** Nothing of the argument is needed, so its domain is `NEVER`. For a name this is accepted, but for an `as_fieldop` it is an error.

Two more forms fail for the same reason:

- An element of a `concat_where` of tuples that is not read, e.g. `sc(concat_where(K < 1, (a, b), (b, a)))` with the scan that only reads `t[0]`. `AssertionError` on `roundtrip` and `gtfn`, `AttributeError: 'DomainAccessDescriptor' object has no attribute 'ranges'` on DaCe. `concat_where(...)[0]` works.
- A stencil that reads its argument only in a branch that constant folding removes: `as_fieldop(λ(i) → if True then 0 else ·i)(a)` gives `AssertionError: Node ... already has a type IteratorType` on all backends. I tried this one only in GTIR.

**Expected:** the argument is not computed, and the result is the one of the program without it.

**Cases:** `semantics/as_fieldop_unread_computed_argument`, `semantics/as_fieldop_unread_tuple_element`, `semantics/concat_where_unread_tuple_element`. See also `dace-unread-argument` and `condition-between-tuples`.
