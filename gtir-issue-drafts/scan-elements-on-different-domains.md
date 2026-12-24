# `gtfn` and DaCe: a scan with a tuple result writes wrong elements if its outputs have different domains

```python
@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def sc2(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] * 10 + x, s[1] * 10 + x


@gtx.program
def two(a: KField, b: KField, c: KField):
    sc2(a, out=(b, c), domain=({K: (0, 3)}, {K: (1, 3)}))
```

With `a = [1, 2, 3]` and zeros in `b` and `c`, `b` is `[1, 12, 123]` everywhere. For `c`:

| Backend                              | `c`                                                                   |
| ------------------------------------ | --------------------------------------------------------------------- |
| `roundtrip`, `gtir`                  | `[0, 12, 123]`                                                        |
| `gtfn`                               | `[1, 12, 123]`: element 0 is outside the domain of `c` and is written |
| DaCe, with and without optimizations | `[0, 1, 12]`: the values are shifted by the difference of the starts  |

There is no error. The same happens on fields with a horizontal dimension, and if a field operator calls the scan. If `c` has no element 0, `gtfn` can be expected to write outside of its memory; I did not try it with this program. The cause on `gtfn` is the one of `temporaries-widen-assignment`. Without a backend the program is rejected (`Scan axis 'K[vertical]' has no range, or ranges that differ, in the output domain`).

**Expected:** `c = [0, 12, 123]`. The scan starts at the first level that any of the outputs needs, and each output is written only on its own domain. If this is not wanted, the program should be rejected on every backend, as embedded does.

**Case:** `semantics/scan_start_two_elements`.
