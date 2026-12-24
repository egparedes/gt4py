# `gtfn`: a field with only a vertical dimension fails on an unstructured grid

```python
@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def sc(s: int32, x: int32) -> int32:
    return s + x


@gtx.field_operator
def f(e: EdgeKField, b: KField) -> VertexKField:
    return neighbor_sum(e(V2E), axis=V2EDim) + sc(b)
```

`gtfn` fails with an `AssertionError` in `codegens/gtfn/itir_to_gtfn_ir.py` (the code expects a horizontal dimension in an unstructured domain). `roundtrip`, `gtir` and DaCe compute it. A field operator on a `K` field also fails if it is compiled with `grid_type=UNSTRUCTURED`.

**Expected:** a result, as on the other backends, or an error that says what is not supported.

**Cases:** `semantics/domain_unstructured_vertical`, `semantics/domain_unstructured_vertical_argument`.
