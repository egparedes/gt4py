# `as_fieldop` on an empty domain raises `StopIteration` in embedded execution

To find the type of the result, `iterator/embedded.py:1703` evaluates the stencil at the first position of the domain: `next(iter(_domain_iterator(domain)))`. An empty domain has none. `gtfn` and DaCe accept an empty domain and write nothing. For a reversed domain on DaCe see `dace-reversed-domain`.

**Expected:** an empty field; the type is known from the type inference.

**Cases:** `semantics/domain_empty_as_fieldop`, `semantics/domain_reversed_as_fieldop`.
