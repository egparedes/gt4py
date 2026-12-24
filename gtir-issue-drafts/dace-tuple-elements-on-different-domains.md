# DaCe: wrong values if the elements of a scan result are used on different domains

```python
@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def sc2(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] + x, s[1] + 2 * x


@gtx.field_operator
def shifted(a: KField) -> KField:
    p, q = sc2(a)
    return p(K + 1) + q
```

With `a = [1, 2, 3, 4]` the result is `[5, 12, 22]` on `roundtrip`, `gtir` and `gtfn`. DaCe returns `[3, 9, 18]`: the shift of `p` is lost. There is no error. `p - q(K - 1)`, backward scans, and fields with a horizontal dimension give wrong values too.

**Cause.** The scan writes each column on the domain of the whole operator, which is the union of the domains of the elements. `_create_field_operator_impl` (`lowering/gtir_to_sdfg_fieldop.py`) allocates the result with that shape, but returns it with the origin of the domain of the single element (`tuple(field_origin)`). If the two starts differ, the readers access the wrong level. I found this by reading the code; I have not tried a fix.

The DaCe part of `scan-elements-on-different-domains` shows the same shift by the difference of the starts, so the cause is probably the same.

For a stencil with a tuple result, the map goes over the union, while each result has the size of its own domain. This fails with `InvalidSDFGEdgeError` (memlet out of bounds). The equivalent field operator works.

**Expected:** each element is read at the position where it was written.

**Cases:** `semantics/demand_tuple_elements_scan` (wrong values), `semantics/demand_tuple_elements` (error).
