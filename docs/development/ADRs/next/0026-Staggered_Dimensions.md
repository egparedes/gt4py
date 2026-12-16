---
tags: []
---

# Staggered Dimensions

- **Status**: valid
- **Authors**: Till Ehrengruber (@tehrengruber)
- **Created**: 2026-07-08
- **Updated**: 2026-12-16

> The *encoding* of this record is superseded by
> [ADR 0030](0030-Dimensions_As_Nominal_Types.md): a staggered dimension is the
> edge dimension of a declared dual pair, not a name prefix. The semantics below --
> half-integer positions, the shift convention, and the gtfn treatment -- are
> unchanged.

A **staggered dimension** is a dimension sitting at the **half-integer**
positions of a base dimension. For example, in a cell-centered 2D Cartesian grid
with cells located at `I`, `J`, the edges are located at `I − ½`, `J` and
`I`, `J − ½`. Differentiating between staggered and non-staggered dimensions
avoids accidental errors when fields defined on different entities are combined,
and improves readability by staying close to the mathematical formulation.

## Context

Without a distinction between an entity and its staggered counterpart, fields
living on, e.g., cells and on edges share the same dimension and can be combined
silently even though they are geometrically different. We want the type system to
keep them apart, while still letting users move between the two with an intuitive,
mathematically-flavoured syntax.

## Indexing convention

A shift by a **half-integer** offset moves between a dimension and its staggered
counterpart; an integer offset shifts within the (non-staggered) dimension as
usual.

Let `i_field` be a 1D field of cell values defined on `I`, and `IHalf` the
corresponding staggered dimension of the edges between those cells. Then:

- `i_field(IHalf + 0.5)` → maps edges to the cell value above: `(i−½)+½ = i`
- `i_field(IHalf − 0.5)` → maps edges to the cell value below: `(i−½)−½ = i−1`

```
           ┊      ●      ┊       ●      ┊      ●      ┊
 I               -1              0             1
 IHalf    -1½           -½             +½            +1½
```

Symmetrically, let `ihalf_field` be defined on `I − ½` (i.e. on `IHalf`). Then:

- `ihalf_field(I + 0.5)` → maps cells to the edge above: `i+½`
- `ihalf_field(I − 0.5)` → maps cells to the edge below: `i−½`

### Storage

`ihalf_field.ndarray[idx]` holds the value for logical index
`i = domain.start + idx`, which is *interpreted* as sitting at `i − ½`. In the
example above, `IHalf(0)` therefore sits at `0 − ½ = −½`, i.e. it is the index of
the edge just below the cell `I(0)`. The memory layout is identical to any normal
field; the "half" is purely how the index is interpreted geometrically. This
index arithmetic is encoded in `common.cartesian_shift`.

## Encoding

A Cartesian axis with half-integer positions is a **dual pair** of dimensions
([ADR 0030](0030-Dimensions_As_Nominal_Types.md)): a `CartesianAxisPoint` for the
cells and a `CartesianAxisEdge` for the faces between them, declared in the same
module with the same kind, each naming the other. The staggered dimension is the
edge dimension. Its spec records its `cartesian_role` and its `dual`, and the
helpers `is_staggered`, `flip_staggered` and `as_non_staggered` read them. Only a
dimension of a dual pair can be shifted by a half-integer, which makes a doubly
staggered dimension and a staggered mesh location errors.

This record first encoded a staggered dimension as its base dimension's name with an
internal `_Staggered` prefix, so that the frontend, the IR and the backends needed no
change to carry the marker. The dual pair replaces the prefix, which cannot name a real
type.

## Dimension Constraints

**A dimension and its staggered counterpart must not appear together** in the
same field or domain. This follows directly from the geometric meaning of
staggered dimension and is enforced by `check_dims` (`common`), which
raises otherwise. Other functions may rely on this, e.g. `order_dimensions` orders an
edge dimension as its point dimension.

## gtfn backend

In gtfn a staggered dimension is emitted as a C++ `using` alias of its base
dimension's tag (`_collect_tag_definitions` in `itir_to_gtfn_ir.py`): the mangled
name of the edge dimension's tag becomes an alias of the type of the point
dimension's tag (see `codegen_utils.codegen_name`). Axis literals keep the edge
dimension's tag, which the alias makes the same type.

The reason is that gtfn lowers a shift to an integer offset along a SID axis, and
a half-integer shift produces exactly such an offset (see
`cartesian_shift`). But a staggered shift also *relocates* the
field onto the staggered dimension, a different axis identity. If the staggered
dimension were its own C++ axis, reproducing that would require not just shifting the
SID but also *renaming* its axis from the base tag to the staggered tag — which
the gtfn shift primitive cannot do. Aliasing the two tags makes the base and its
staggered counterpart a single axis, so the relocation collapses into the plain
offset shift and no axis has to be renamed.
