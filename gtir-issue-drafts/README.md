# Issue drafts from the definition of GTIR

One file per defect; the name is the one that `deviations.toml` of the suite uses (`draft:<name>`). Nothing here is filed. Reproduced on `main` at `5eb3fdc19`. The cases are in `tests/next_tests/gtir_reference`, on these branches:

| Branch                            | Drafts                                                        |
| --------------------------------- | ------------------------------------------------------------- |
| `gtir-definition-types`           | syntax and types                                              |
| `gtir-definition-semantics`       | stencils, scalars and statements                              |
| `gtir-definition-scans-lists`     | lists, `concat_where` and scans                               |
| `gtir-definition-passes`          | the checks of the passes, and the replay of existing programs |
| `gtir-definition-random-programs` | found by random programs                                      |

## Defects that programs written in the frontend can reach

Each was checked by running such a program. For the other drafts the frontend has not been tried, unless the draft says so.

**Memory outside of a domain is written:**

- `temporaries-widen-assignment` (`gtfn`)
- `dace-reversed-domain`
- `scan-elements-on-different-domains` (`gtfn`; on DaCe wrong values)

**Wrong values without an error:**

- `domain-of-missing-neighbors` (`gtfn`): two reductions in a row on a mesh with missing neighbours, on a domain given as numbers
- `dace-tuple-elements-on-different-domains`: two results of one scan, read at different levels
- `scan-fusion-copies-scan` (DaCe with an option that is off by default)
- `dace-exchange-through-out`, `tuple-assignment-to-its-inputs`
- `constant-folding-integer-division` (`gtfn`, DaCe): a constant and a field give different quotients
- `mod-of-negative-numbers`, `minimum-maximum-nan`, `power-of-integers`

**An error on a valid program:**

- `unread-computed-argument`, `condition-between-stencils-of-tuples` (all backends)
- `constant-folding-minimum-maximum` (`roundtrip`, `gtfn`)
- `gtfn-unstructured-vertical-domain`, `gtfn-reduce-local-field`
- `dace-list-get` (the first defect of the draft)
- `dace-name-of-scan-parameter`
- `gtir-backend-infinity`, `embedded-lists`
