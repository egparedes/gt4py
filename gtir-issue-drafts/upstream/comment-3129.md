<!-- comment on PR #3129 -->

I ran a few programs that give wrong values or fail on `main` with this PR. I replaced `axis=K` by a `range` with the levels that are read.

| Program                                                                                      | `main`                                     | This PR                                       |
| -------------------------------------------------------------------------------------------- | ------------------------------------------ | --------------------------------------------- |
| `p, q = scan(a)`, then `p(K + 1) + q`                                                        | DaCe: wrong values                         | right                                         |
| two outputs on different domains, `out=(b, c), domain=({K: (0, 3)}, {K: (1, 3)})`            | wrong values on DaCe, `gtfn` writes `c[0]` | DaCe is right, **`gtfn` still writes `c[0]`** |
| a scan that reads another scan at two levels, DaCe with `scan_fusion_scope="field_operator"` | wrong values                               | right                                         |
| `x, y = scan_of_tuple(t) if c else scan_of_field(b)`                                         | `AttributeError` on all backends           | right                                         |
| a computed argument that the scan does not read                                              | `ValueError` on all backends               | the same                                      |

The third row needs a wider range than the levels where `main` starts, so the values differ from `main`, but all backends agree.

For the second row, `create_global_tmps` replaces the domain of `c` by the one that is inferred for the whole scan.

On `49476f73a`:

```text
expected    b = [1 12 123], c = [0 12 123]
embedded    (array([  1,  12, 123], dtype=int32), array([  0,  12, 123], dtype=int32))
roundtrip   (array([  1,  12, 123], dtype=int32), array([  0,  12, 123], dtype=int32))
gtir        (array([  1,  12, 123], dtype=int32), array([  0,  12, 123], dtype=int32))
gtfn        (array([  1,  12, 123], dtype=int32), array([  1,  12, 123], dtype=int32))
dace        (array([  1,  12, 123], dtype=int32), array([  0,  12, 123], dtype=int32))
```

<details>
<summary>Complete script</summary>

```python
import numpy as np

import gt4py.next as gtx
from gt4py.next import int32
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


K = gtx.Dimension("K", kind=gtx.DimensionKind.VERTICAL)
KField = gtx.Field[gtx.Dims[K], int32]


@gtx.scan_operator(range=(K, 0, 3), forward=True, init=(int32(0), int32(0)))
def sc2(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] * 10 + x, s[1] * 10 + x


@gtx.program
def two(a: KField, b: KField, c: KField):
    sc2(a, out=(b, c), domain=({K: (0, 3)}, {K: (1, 3)}))


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3], dtype=np.int32))
    b = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    c = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    two.with_backend(backend)(a, b, c, offset_provider={})
    return b.asnumpy(), c.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "b = [1 12 123], c = [0 12 123]")
    for name, backend in BACKENDS.items():
        try:
            result = run(backend)
        except Exception as error:
            result = f"{type(error).__name__}: {str(error).strip().splitlines()[:1]}"
        print(f"{name:11}", result)
```

</details>

🤖 Written by an agent on my behalf.
