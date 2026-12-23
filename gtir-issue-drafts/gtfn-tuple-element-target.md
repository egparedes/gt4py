# `gtfn` does not accept an element of a tuple as the target of an assignment

`out[1] @ domain ← a` with a tuple parameter `out` ends in an `AssertionError` without a message in `_visit_output_argument` (`itir_to_gtfn_ir.py:481`), which accepts only a name or a tuple of names. The other backends accept the statement.

**Expected:** the assignment works, since the element is a field like any other.

**Case:** `semantics/set_at_tuple_element`.
