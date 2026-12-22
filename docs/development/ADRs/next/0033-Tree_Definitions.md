---
tags: [general]
---

# Tree Definitions

- **Status**: valid
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-22
- **Updated**: 2026-12-22

This supersedes [0032 - Tree Traversal and Reconstruction](0032-Tree_Traversal_and_Reconstruction.md).

In the context of generic tree code in `gt4py.eve` and `gt4py.next`, facing several places which decide on their own what the children of an object are, we decided to describe a tree with one class, `gt4py.eve.trees.TreeDefinition`, which also has all the operations, and accept that the caller has to choose a definition.

## Context

The same object can be a tree in different ways. A `list` in a `tuple` is a branch for a visitor, but one leaf for a map over field arguments. `TupleType` has fields as an IR object, and elements as a type.

ADR 0032 kept two views, with one definition of the children in each of them. The containers were still listed in five places: the registry of `eve/trees.py`, `NodeTranslator`, `TemplatedGenerator`, the fingerprinting and the `collection_type` arguments of `tree_map`. A type added to the registry could be walked, but the translator deep-copied it. Each object was also dispatched up to three times, by `singledispatch`, by a generator and by `isinstance` chains.

## Decision

A `TreeDefinition` maps classes to a `Branch`. A `Branch` has functions to take an object of this class apart into its children, and to put it together again. The objects of all the other classes are leaves.

- The rule for a class is the one for its first base class which has a rule, or else the one for the most specific abstract base class. It is computed once per class.
- A definition does not change after it was created. `extended()` creates a new one with more rules. There is no registry for everybody: a cache does not have to be invalidated, and code cannot change the trees of other code.
- The operations are methods: `walk_values()`, `walk_items()`, `leaves()` and `map()`.

| Definition                                     | Branches                                   |
| ---------------------------------------------- | ------------------------------------------ |
| `eve.trees.TUPLE_TREE`                         | tuples                                     |
| `eve.trees.CONTAINER_TREE`                     | sequences, sets, mappings                  |
| `eve.NODE_TREE`                                | the same and `eve.Node`                    |
| `type_info.TYPE_TREE`                          | `TupleType`, `NamedCollectionType`         |
| `named_collections.NAMED_COLLECTION_TREE`      | tuples, named tuples, dataclasses of users |
| `iterator.ir_utils.tuple_tree.MAKE_TUPLE_TREE` | calls of `make_tuple` in the iterator IR   |

Visitors, translators and `TemplatedGenerator` use the definition in their class attribute `tree_definition`, by default `NODE_TREE`. To work with another container, extend `NODE_TREE` and set the attribute.

`map()` takes the structure from the first tree. Where it has a leaf, the objects of the other trees are passed to the function unchecked. Where it has a branch, the others must have a branch with the same number of children, and the same keys if there are any.

Recursions with logic per level (early exits, context, side effects before the children) and hot runtime paths, e.g. the argument conversion in `runners/gtfn.py`, stay hand-written.

### Out of scope

Fingerprinting ([ADR 0023](0023-Fingerprinting.md)) has its own description of the content of an object. The visitors of the old `gt4py.cartesian` frontend, `content_hash` and the code for type annotations work on different structures.

### Leaves in visitors

`generic_visit()` calls `visit()` for each child, except for immutable leaves, such as numbers, strings, enum members, `None` and `frozen="strict"` datamodels (e.g. types), without a `visit_*` method. A strict datamodel is a leaf of `NODE_TREE`, also if it is a collection. It is only opened if a definition has a branch for its class. Before, this exception depended on which classes the visitor class had seen before.

### Protocols of fields

Looking up the class of a field must be fast, since `map()` and `leaves()` run for each call of a program. Before Python 3.14, classes derived from `typing_extensions.Protocol` have a metaclass with a `__hash__` written in Python. The protocols of fields are therefore derived from `typing.Protocol`.

## Consequences

- A new container is described in one place, for walks, visitors, translators and maps.
- Using the wrong definition is not an error: a `list` is one leaf in `TUPLE_TREE`.
- Python does not check that the functions of a `Branch` agree on the order of the children.
- A class which is registered with an abstract base class (`Sequence.register(MyClass)`) after its first use in a tree stays a leaf.
- The table of a definition keeps the classes alive which it has seen. This only matters for classes created at run time.

## Alternatives considered

- **Keep two views** (ADR 0032). It rejected a `rebuild` function for all containers and a cached dispatch, because of the cost for each list, and of invalid caches after a registration. With one lookup per class and definitions which do not change, both reasons are gone, and visitors and translators are faster than before.
- **One description per object** instead of per class. It is a simpler contract, but it creates an object for each node. Walks and translators were slower in our measurements.
- **Methods on the classes**, such as `__children__`. Builtin types need a table anyway, and a class could only have one meaning.
- **`optree`**. It is slower for scalars, small tuples and programs, cannot return the inner nodes and fails for very deep trees.
