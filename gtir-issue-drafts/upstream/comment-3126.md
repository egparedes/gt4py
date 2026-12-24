<!-- comment on PR #3126 -->

This also corrects three programs written directly in GTIR, which fail on `main`:

- a condition that becomes constant only when a tuple is simplified: DaCe fails in `gt_substitute_compiletime_symbols`
- `if c then a else concat_where(I < 1, a, b)` with tuples of fields, as an argument of a stencil: `AssertionError` on `roundtrip`, `gtfn` and DaCe
- `if c then a else b` with tuples of fields, as an argument of a stencil: `Isolated node` on DaCe

I have not found programs of the frontend that fail in these ways.

🤖 Written by an agent on my behalf.
