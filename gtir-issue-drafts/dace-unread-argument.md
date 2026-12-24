# DaCe backend: a stencil that does not read one of its arguments fails

`as_fieldop(λ(i) → 7, c⟨ IDimₕ: [0, 2[ ⟩)(a)` fails in the lowering: `AttributeError: 'NoneType' object has no attribute 'get_local_view'` (`gtir_to_sdfg_fieldop.py:73`). The same happens if constant folding removes the only use, as in `if True then ·i else ·j`. The other backends compute the right result.

The domain inference finds that nothing of the argument is needed, and then the argument is not lowered.

In the three frontend programs that I tried, this does not happen: a scan with an unused parameter, one that uses only its state, and `where` with a condition that is always true. In all of them the argument was a parameter of the operator. If it is computed, the program fails on every backend, see `unread-computed-argument`.

**Cases:** `semantics/as_fieldop_unread_argument`, `semantics/as_fieldop_unread_argument_condition`, `scalars/infinity_compare`.
