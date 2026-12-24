# A condition between two operators with tuple results fails if the first one takes a tuple

```python
@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def of_tuple(s: tuple[int32, int32], t: tuple[int32, int32]) -> tuple[int32, int32]:
    return s[0] + t[0], s[1] + t[1]


@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def of_field(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] + x, s[1] + 2 * x


@gtx.field_operator
def f(t: tuple[KField, KField], b: KField, c: bool) -> KField:
    x, y = of_tuple(t) if c else of_field(b)
    return x * y
```

All four backends fail while compiling: `AttributeError: 'DeferredType' object has no attribute 'types'`. It works if the operators are not scans, or if the tuple is returned directly. In GTIR it also works if the two branches are exchanged.

**Cause.** `transform_propagate_to_if_on_tuples_cps` in `transforms/collapse_tuple.py` checks that one of the branches has a tuple type, and then takes the type of the first one. Here that is still a `DeferredType`.

**Expected:** the type of either branch, or of both after an inference.

**Case:** `semantics/if_fields_stencil_of_tuple`.
