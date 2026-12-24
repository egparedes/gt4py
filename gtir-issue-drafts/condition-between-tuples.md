# `gtfn` and `roundtrip`: conditions between tuples of fields can lose their domain

Two programs fail with an `AssertionError`, because a pass expects that the domain inference has stored a domain for an expression, and it has none:

| Expression                                                                               | Where                                                          |
| ---------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| `{if c then a else {b, d}, b}`, with a tuple of fields `a` and fields `b` and `d`        | `transform_fuse_make_tuple` in `transforms/fuse_as_fieldop.py` |
| `if c then a else concat_where(IDimₕ < 1, a, b)` as an argument, with tuples `a` and `b` | `transforms/concat_where/transform_to_as_fieldop.py`           |

DaCe computes the first. It fails on the second with the error of `dace-if-tuple-argument`. `gtir` computes the first; the second needs infinity, see `gtir-backend-infinity`.

The field operators with the same structure that I tried work on `roundtrip`, `gtfn` and DaCe.

The second assertion is also the one of `unread-computed-argument` for a `concat_where` of tuples, but here every element is read.

**Expected:** the values of the selected branch.

**Cases:** `semantics/if_fields_tuple_in_tuple`, `semantics/if_fields_concat_where_argument`.
