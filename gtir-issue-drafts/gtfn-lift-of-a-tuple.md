# `gtfn`: a lifted stencil that reads a tuple fails

A `lift` whose stencil reads the elements of a tuple argument is not inlined, and the code generation fails with `EveValueError: Symbols {SymbolRef('lift')} not found`. The other backends compute it. The case has a condition in the lifted stencil; the frontend has not been tried.

**Expected:** a result, or an error that says that this `lift` is not supported.

**Case:** `semantics/lift_tuple_argument`.
