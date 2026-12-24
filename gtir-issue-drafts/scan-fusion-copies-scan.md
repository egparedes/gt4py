# DaCe with `fuse_scan_inputs`: wrong values if a scan reads another scan at two levels

```python
@gtx.scan_operator(axis=K, forward=False, init=int32(0))
def back(s: int32, x: int32) -> int32:
    return s + x


@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def fwd(s: int32, x: int32) -> int32:
    return s * 10 + x


@gtx.field_operator
def f(a: KField) -> KField:
    x = back(a)
    return fwd(x(K + 1) + x)


@gtx.program
def p(a: KField, out: KField):
    f(a, out=out, domain={K: (0, 3)})
```

With `a = [1, 2, 3, 4, 5]` the first three elements are `[19, 206, 2071]`. DaCe with the options `fuse_scan_inputs=True` and `scan_fusion_scope="field_operator"` returns `[15, 162, 1627]`, without an error. DaCe without these options (the default) and with the scope `"immediate"` is right, and so is `gtir`.

**Cause.** The pass moves `x(K + 1) + x` into the scan `fwd`. A scan on DaCe can't have shifts, so `_LiftScanShifts` (`transforms/scan_fusion.py`) makes an argument of its own for `x(K + 1)`, and copies the expression of `x`, which is a scan. Then the domains are inferred again, and each copy starts at the first level that its own reader needs: level 2 for `x`, and level 3 for `x(K + 1)`. Before, there was one scan that started at level 3.

**Expected:** the scan is not copied, for example by a `let`.

**Case:** `semantics/demand_scan_shifted_in_scan`, on the passes only. It passes on DaCe with the default options.
