# Issue drafts from the definition of GTIR

One file per defect; the name is the one that `deviations.toml` of the suite uses (`draft:<name>`). Nothing here is filed. Reproduced on `main` at `5eb3fdc19`. The cases are in `tests/next_tests/gtir_reference` on the branches `gtir-definition-types` (drafts on syntax and types) and `gtir-definition-semantics` (the others).

These drafts also affect programs written in the frontend, checked by running one: `dace-reversed-domain` (overwrites memory), `tuple-assignment-to-its-inputs`, `mod-of-negative-numbers`, `minimum-maximum-nan` and `power-of-integers`. For the others the frontend has not been tried, unless the draft says so.
