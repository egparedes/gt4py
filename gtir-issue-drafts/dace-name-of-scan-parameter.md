# DaCe: a scalar in a domain can't have the name of a parameter of a scan

```python
@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def fwd(s: int32, x: int32) -> int32:
    return s * 10 + x


@gtx.field_operator
def plain(a: KField) -> KField:
    return fwd(a)


@gtx.program
def dom(a: KField, out: KField, s: int32):
    plain(a, out=out, domain={K: (0, s)})
```

DaCe fails with `FileExistsError: Cannot create symbol "s", the name is used by a data descriptor.` The other backends compute it. In GTIR the same happens if the name is the one of an iterator of the scan.

**Expected:** the names in a scan are independent of the ones of the program.

**Case:** `semantics/domain_named_like_scan_state`.
