---
tags: [general]
---

# Tree Traversal and Reconstruction

- **Status**: superseded
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-22
- **Updated**: 2026-12-22

**This document is superseded by** [0033 - Tree Definitions](0033-Tree_Definitions.md).

In the context of walking and rebuilding trees in `gt4py.eve` and `gt4py.next`, facing many hand-written recursions that each decide on their own what a container is, we decided to keep two views of a tree (IR trees, and value and type trees), each with one definition of the children of an object, and to share one mapper (`tree_map`) and one function to read leaves (`tree_leaves`) for value and type trees. We considered one generic layer for both views and accept that walks, visitors and `tree_map` stay separate.

## Context

The two views have different answers to "is this a container", so they cannot share one container predicate:

| View                 | Containers                                                                                                 | Leaves                                        |
| -------------------- | ---------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| IR trees             | `eve.Node`, `Sequence`/`Set` (not `str`/`bytes`), `Mapping`, any type registered with `register_tree_like` | everything else                               |
| Value and type trees | the `collection_type` of the call: `tuple` by default, `ts.COLLECTION_TYPE_SPECS` for types                | everything else, including lists and IR nodes |

They also ask different questions: IR trees are walked in several orders and transformed by visitors, value and type trees are mapped bottom-up or flattened.

## Decision

Every view has one place that defines the children of an object:

- **IR trees** use the registry in `gt4py.eve.trees`. All walks and `NodeVisitor` go through it.
- **Value and type trees** use `gt4py.next.utils` with an explicit `collection_type`. Types go through the adapter `type_info.tree_map_type` and named collections through `named_collections.tree_map_named_collection`.

### Rebuilding IR trees

`NodeTranslator.generic_visit` keeps its own `isinstance` chain, so that the common containers do not pay for a dispatch. It agrees with the registry for lists, tuples, named tuples, sets, dicts and their subclasses, which is checked by tests. The known difference is a custom type registered with `register_tree_like`: walks and visitors traverse it, but the translator deep-copies it. No such type is registered outside `eve/trees.py`. If one is needed, the registry should get a function to rebuild it.

### Helpers for value and type trees

- `utils.tree_map(fun, collection_type=..., ...)` maps one or several trees bottom-up. The first tree defines the structure: where it has a leaf, the others are passed to `fun` unchecked. Where it has a collection, all trees must be collections of the same length (`TypeError` and `ValueError` otherwise, also under `python -O`).
- `utils.tree_leaves(tree, collection_type=..., with_path_arg=...)` returns the list of leaves in pre-order, optionally with their paths. It returns a list and not an iterator, because the trees are small and a generator costs more than it saves. `utils.flatten_nested_tuple` and `type_info.primitive_constituents` are built on it.

### `make_tuple` trees in the iterator IR

A nested `make_tuple` expression is a value tree written as IR. Neither view fits: a `make_tuple` is a `FunCall`, so a map over `itir.FunCall` would descend into every call. `iterator/ir_utils/tuple_tree.py` has a map for these trees, where only `make_tuple` calls are containers, and a check of all leaves, which also looks through `tuple_get`.

### When to use the helpers

New code uses these helpers unless a plain recursion is clearer. Recursions with logic per level (early exits, context, side effects before the children) and hot runtime paths, e.g. the argument conversion in `runners/gtfn.py`, stay hand-written: on small tuples a generic map is slower than a specialized recursion.

### Out of scope

Fingerprinting ([ADR 0023](0023-Fingerprinting.md)), the visitors of `gt4py.cartesian`, `content_hash` and the walkers of type annotations work on different trees or need different semantics.

## Consequences

- There is one definition of a leaf and of a path for value and type trees.
- Trees of different shapes raise an error in `tree_map` instead of being truncated under `python -O`.
- There is still no single place to define a new kind of container for both views.

## Alternatives considered

- **One table of recipes per container kind**, from which walks, visitors and translators are generated. The generated translator was the same as the hand-written one, but mypy, ruff and coverage cannot see generated code.
- **A registered `rebuild` function for every container** in `NodeTranslator`. The dispatch adds a cost to every list, and thus to every `FunCall`, and nothing in the code base needs it.
- **`tree_map` for every recursion** in `gt4py.next`. It is slower on hot paths and cannot express pruning or side effects before the children.
- **`optree` or `jax.tree_util`**. They bring a global registry for a problem that a `collection_type` argument solves.
