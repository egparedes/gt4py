# Iterator embedded: elements of neighbour lists fail with skip values and with constant lists

Two gaps in `iterator/embedded.py`. Both are reached from the frontend.

**A missing neighbour shifts the ones after it.** `neighbors` builds the list from the valid neighbours only (line 1375), so the position in the table is lost. `list_get(1, …)` then finds nothing if neighbour 0 is missing, and returns `_UNDEFINED`. With the table `[[0, 1], [-1, 2], [-1, 2]]`:

| Frontend expression                                         | `roundtrip`          | `gtir`                                                    |
| ----------------------------------------------------------- | -------------------- | --------------------------------------------------------- |
| `e(V2E)[V2EDim(1)]`                                         | right                | `TypeError: Cannot assign an object of type '…Undefined'` |
| `w[V2EDim(1)]`, `w` with the dimensions vertex and `V2EDim` | the same `TypeError` | the same `TypeError`                                      |

When such a list is stored in a temporary, the result can be wrong without an error: `semantics/list_field_of_lists` gives `[3.0, 1e-323, 0.0]` on `gtir` instead of `[3.0, 4.0, 0.0]`. The valid neighbour is stored at position 0 and read at position 1, which was never written.

**`list_get` does not work on a constant list.** `_ConstList` has no `values` (line 1389): `AttributeError: '_ConstList' object has no attribute 'values'`. `(e(V2E) + 1.0)[V2EDim(1)]` fails with it on `roundtrip`, also without skip values. `gtir` computes it if the table has no skip values.

`gtfn`, embedded field execution and DaCe without optimizations compute all of these right.

**Expected:** a list keeps a place for every column of the table, and `list_get` of a constant list gives the constant.

**Cases:** `semantics/list_get_after_missing`, `semantics/list_field_of_lists`, `semantics/list_get_constant`, `semantics/list_get_map_constant`.
