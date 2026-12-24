# Issue drafts from the definition of GTIR

One file per defect; the name is the one that `deviations.toml` of the suite uses (`draft:<name>`). Nothing here is filed. Reproduced on `main` at `5eb3fdc19`, and those with a script in `upstream/reproducers` also at `bef1a72e6`. The cases are in `tests/next_tests/gtir_reference`, on these branches:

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

## Proposal for filing

`upstream/` has texts that can be posted as they are. They do not need the definition. Almost all have a complete script and its output. Nothing is posted without approval.

### Existing PRs and issues

The suite ran on the open PRs below, each merged into the top of the stack. An expected failure that starts to pass shows a correction.

| PR or issue                           | Result                                                                                                                                                                                                                                                                                 | Text           |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| #2926, skip values in domains         | corrects `domain-of-missing-neighbors`                                                                                                                                                                                                                                                 | `comment-2926` |
| #2987, branches of a field-level `if` | corrects `temporaries-widen-assignment` for conditions; not for scans with two domains and not for `concat_where` with tuples                                                                                                                                                          | `comment-2987` |
| #3126, dead code elimination          | corrects `dace-constant-condition`, `dace-if-tuple-argument`, and the second program of `condition-between-tuples`                                                                                                                                                                     | `comment-3126` |
| #3129, vertical range for scans       | corrects `dace-tuple-elements-on-different-domains` for scans and `scan-fusion-copies-scan`; the frontend programs of `condition-between-stencils-of-tuples` and `dace-name-of-scan-parameter` work; `gtfn` still writes outside of the domain in `scan-elements-on-different-domains` | `comment-3129` |
| #1219, modulo in Python and C++       | the issue exists for `mod-of-negative-numbers`                                                                                                                                                                                                                                         | `comment-1219` |
| #3043, #3045                          | change nothing in the suite                                                                                                                                                                                                                                                            |                |

### New issues that can be filed now

In this order:

01. `dace-reversed-domain`: writes outside of memory
02. `scan-elements-on-different-domains`: writes outside of the domain
03. `dace-tuple-elements-on-different-domains`
04. `results-assigned-to-inputs` (from `tuple-assignment-to-its-inputs` and `dace-exchange-through-out`)
05. `unread-computed-argument`
06. `condition-between-stencils-of-tuples`
07. `constant-folding-integer-division`, together with `embedded-integer-division`: it asks for one rule, the definition is not needed
08. `power-of-integers`
09. `constant-folding-minimum-maximum`
10. `gtfn-reduce-local-field`
11. `dace-list-get`
12. `dace-name-of-scan-parameter`
13. `gtfn-unstructured-vertical-domain`
14. `scan-fusion-copies-scan`, which is not the default
15. `embedded-iterator-gaps` (from `gtir-backend-infinity` and `embedded-lists`)

Two are better as a small PR than as an issue: `trace-shifts-recursion-limit` and `workshop-diffusion-field-type`.

### Two drafts that need a decision first

`minimum-maximum-nan` and `constant-folding-floating-point` are defects only if the rule of the definition is accepted, so they wait for the discussion of the ADR.

### Drafts about GTIR only

The other 32 were found in programs written directly in GTIR. Upstream they are only understandable with the suite, so they wait until it is merged. The deviations in the suite record them in the meantime. They then become six issues with a list each:

| Issue                       | Drafts                                                                                                                                                                                                                                                           |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Type inference              | `inference-domain-of-scan-without-arguments`, `inference-domain-of-stencil-with-free-names`, `inference-fields-and-domains`, `inference-scalar-operands`, `inference-shift-without-connectivities`, `inference-stencils`                                         |
| Parser                      | `literal-value-not-checked`, `removed-grammar-productions`                                                                                                                                                                                                       |
| Passes and several backends | `argument-read-at-two-locations`, `concat-where-product-domain`, `condition-between-tuples`, `fusion-name-of-scan-parameter`, `index-not-an-argument`, `map-tuple-in-stencils`, `names-from-outside-a-stencil`, `tuple-get-of-a-stencil`                         |
| `gtfn`                      | `gtfn-can-deref-cartesian`, `gtfn-computed-neighbor-index`, `gtfn-lift-of-a-tuple`, `gtfn-tuple-element-target`                                                                                                                                                  |
| DaCe                        | `dace-cast-types`, `dace-concat-where-scan`, `dace-constant-condition`, `dace-if-stmt`, `dace-if-tuple-argument`, `dace-list-entries`, `dace-neighbors-in-branch`, `dace-shift-in-missing-dimension`, `dace-tuple-stencil-to-its-inputs`, `dace-unread-argument` |
| Iterator embedded           | `embedded-empty-domain`, `embedded-scalar-types`                                                                                                                                                                                                                 |
