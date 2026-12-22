---
tags: []
---

# Fingerprints as Folds over Trees

- **Status**: valid
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-22
- **Updated**: 2026-12-22

This replaces the implementation described in [0023 - Fingerprinting](0023-Fingerprinting.md) (the three layers, and how to customize them). The requirements, the difference between strict and lenient fingerprints, and the use in the caches stay as described there.

In the context of fingerprinting, facing a second generic tree library with its own dispatch, its own description of one level of an object and its own traversal, we decided to compute a fingerprint as a fold over a `TreeDefinition` ([ADR 0033](0033-Tree_Definitions.md)), and accept that all the digests change.

## Decision

A *content tree* contains everything that makes an object different from another one. Its only leaves are primitive values (`int`, `str`, `None`, ...). Any other object is a branch: the children of a dataclass are its fields, those of a dictionary are its items, that of a class is its qualified name. What is part of a fingerprint is only decided in the content tree.

`TreeDefinition.fold()` reduces a tree to one value, from the leaves to the root. It is iterative, computes the result of a shared object once, and can describe a cycle by its relative depth. `gt4py.eve.fingerprinting.fingerprint(obj, content_tree)` is a fold with this function:

- The digest of a leaf covers its class and its value.
- The digest of a branch covers its class, the names and the number of its children, and their digests. The digests are sorted if the order of the children has no meaning.

There are two content trees, `STRICT_CONTENT_TREE` and `LENIENT_CONTENT_TREE`, for `strict_fingerprinter` and `lenient_fingerprinter`. To change what is included, extend one of them:

```python
_CONTENT_TREE = fingerprinting.LENIENT_CONTENT_TREE.extended(
    {eve.Node: lambda cls: fingerprinting.content_branch(cls, skip=("location", "type"))}
)


def lenient_ir_fingerprinter(obj):
    return fingerprinting.fingerprint(obj, _CONTENT_TREE)
```

The module is in `gt4py.eve`, together with `gt4py_metadata`, since it does not depend on `gt4py.next`.

The content trees do not use the rules of `CONTAINER_TREE`. A container of an unknown class can have more state than its elements, e.g. the length of a `collections.deque`.

## Consequences

- The class of an object is looked up once per class, and the fields of a dataclass are read with one call. Fingerprints of IR programs are several times faster.
- The digests are different from those of older versions. Entries of persistent caches are not found any more, and are built again.
- Nodes with a field called `values` can be fingerprinted.
- Attributes in the `__slots__` of a subclass of a container are part of its fingerprint. It is an error if they cannot be fingerprinted, as for the attributes of any other object.
- A member of any enum class is identified by its class, name and value, also if the class derives from a primitive type.
- These collisions are known and accepted, as before:
  - Attributes added to a subclass of a primitive type are ignored.
  - The class of an instance is only included by name, also in the strict fingerprint. Instances of two local classes with the same qualified name can have the same fingerprint.
  - The lenient fingerprint knows a builtin method only by its name.
