# GTIR grammar still has the productions of closures and fencils

`GRAMMAR` in `iterator/pretty_parser.py` contains `stencil_closure` and `fencil_definition`, whose nodes no longer exist. The transformer has no method for them, so `pparse("a ← (f)(a) @ o;")` returns a `lark.Tree` instead of an error or a node.

**Expected:** remove both productions, so that the text is a syntax error.

**Case:** `syntax/set_at_closure`.
