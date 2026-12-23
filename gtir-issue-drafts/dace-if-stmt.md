# DaCe backend executes both branches of an `IfStmt`

```
p(c, a, b, out) {
  if (c) { out @ c⟨ IDimₕ: [0, 2[ ⟩ ← a; } else { out @ c⟨ IDimₕ: [0, 2[ ⟩ ← b; }
}
```

With `c = true` the result is `b`: the second branch runs after the first and overwrites it, without any error. Nothing in `runners/dace` handles the node `IfStmt`.

The frontend does not generate `IfStmt`; it can only reach the backend from hand-written GTIR.

**Expected:** an error that the statement is not supported, or support for it.

**Case:** `semantics/if_stmt_true`.
