# The `gtir` backend fails on every `concat_where` with a condition like `K < 2`

```python
@gtx.field_operator
def f(a: KField, b: KField) -> KField:
    return concat_where(K < 2, a, b)
```

`roundtrip.gtir` fails with `NameError: name 'InfinityLiteral' is not defined`. The condition is a domain without a start, whose bound is `InfinityLiteral.NEGATIVE`. `EmbeddedDSL` in `runners/roundtrip.py` has no visitor for this node, so the Python code contains its `repr`. On `roundtrip.default` the transformations remove these bounds before the code is generated.

The tests of the frontend expect the failure: `uses_concat_where` is marked for this backend in `tests/next_tests/definitions.py`.

**Expected:** the generated code has an infinite bound, and `concat_where` works. Alternatively, an error that says that the backend does not support `concat_where`.

**Cases:** the 22 cases under this name in `deviations.toml`, for example `semantics/domain_set_less`.
