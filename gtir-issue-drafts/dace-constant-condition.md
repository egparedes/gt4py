# DaCe: a constant condition that is hidden in a tuple fails

```text
as_fieldop(λ(i) → (λ(x) → (if x then 1 else 0) × (·i + (if x then 1 else 0)))((λ(y) → y[1] > 0)({·i, 2})))(a)
```

The condition is `2 > 0`, but the passes simplify the tuple only after the constants are folded. DaCe then fails in its optimization (`gt_substitute_compiletime_symbols`): `AttributeError: 'NoneType' object has no attribute 'in_connectors'`. The other backends compute it. With `2 > 0` written directly, or with one use of `x`, DaCe computes it too.

Two scan operators with such a condition work on DaCe.

**Expected:** a result.

**Case:** `semantics/if_constant_tuple_element`.
