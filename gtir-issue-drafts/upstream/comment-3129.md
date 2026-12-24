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

🤖 Written by an agent on my behalf.
