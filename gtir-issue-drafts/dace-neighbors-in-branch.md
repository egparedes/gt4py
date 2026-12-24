# DaCe: `neighbors` in a branch of a condition fails

`as_fieldop(λ(i, j) → if ·i > 0 then 3 else reduce(plus, 0)(neighbors(V2Eₒ, j)))(a, e)` fails in the lowering with a `KeyError` for the dimension of `e`. The other backends compute it.

**Cause.** The code that prepares the branches in `lowering/gtir_to_sdfg_lambda.py` collects the iterators that are shifted in a branch, by looking for `shift`. It takes all others as read at the current position, also the argument of `neighbors`. If the iterator is also shifted in a branch, it works.

`where(a > 0, 3, neighbor_sum(e(V2E), axis=V2EDim))` and three similar field operators work.

**Expected:** the argument of `neighbors` counts as shifted.

**Case:** `semantics/if_neighbors_in_branch`.
