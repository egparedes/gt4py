---
tags: []
---

# Dimensions as Nominal Types

- **Status**: valid
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-09-18
- **Updated**: 2026-12-16

Users declare a dimension as a **class**, which is never instantiated. Calling it makes an
index on it, and subscripting it makes a range on it:

```python
class I(gtx.CartesianDimension): ...


class K(gtx.CartesianDimension, kind=gtx.DimensionKind.VERTICAL): ...


class Cell(gtx.Dimension): ...  # a mesh location: not a Cartesian axis


I  # the dimension         -- annotated `type[gtx.Dimension]`
I(0)  # an index on it        -- an `Index[I]`
I[0:10]  # a range on it         -- an `IndexRange[I]`
```

so `gtx.Field[gtx.Dims[I], gtx.float64]` is valid for any PEP 484 checker, with no GT4Py
mypy plugin for dimensions.

GT4Py itself stores and processes only a **`DimensionSpec`**, an immutable value built once
from the declaration. The class is a thin handle for it.

## Context

`Dimension` was a frozen dataclass whose instances are values, not types. Two consequences
drove this change.

**Dimensions were not usable as types.** `Field[[IDim], float64]` needed a dedicated mypy
plugin that substituted four distinct placeholders for dimensions and shared one for the rest,
made `TypeVar`s over dimensions impossible, and served no other checker (see #2503).

**Names need to agree in too many places.** A neighbor connectivity is spread over four
independently authored strings that must match: the `FieldOffset` tag, the Python variable it
is bound to, the local `Dimension`'s name, and the `offset_provider` key. Nothing checks them
against each other at declaration time. A dimension that is a Python type with a qualified name
makes it possible to declare these names once.

The legacy call `Dimension("I")` is removed: a dimension is declared with a `class` statement.

## Decision

### The spec is what GT4Py stores

A `DimensionSpec` holds:

- `value`: the qualified name of the declaring class (`__qualname__`);
- `kind`: its `DimensionKind`;
- `module`: the module of the declaring class;
- `is_cartesian_axis`: whether the dimension lies on a Cartesian axis;
- `cartesian_role` and `dual`: for a dimension of a dual pair (see *Dual pairs* below), its
  role, point or edge, and the `value` of the other dimension of the pair.

Two specs are the same dimension exactly when all their fields are equal. The spec is frozen
and slotted, and caches its hash, since specs are dictionary keys on the hot paths of embedded
execution.

The **tag** of a spec is `f"{module}:{value}"`, with exactly one colon. The same class name in
another module is another dimension, as for any Python symbol. A spec built without a class
has an empty module, and its tag starts with the colon (`:I`); the colon keeps such a tag
apart from any qualified name and makes every tag split the same way.

Everything inside GT4Py holds specs: the domains of fields, connectivities and their types,
`FieldOffset`, the scan axis, the type specifications, the IR and the backends. A type
specification or an IR node that holds a dimension rejects a class.

### Classes are a thin handle, converted once at the boundary

The class declaration builds the spec and stores it on the class (`I.spec`, `I.tag`). Every
public constructor and entry point that takes a dimension accepts a `DimensionLike`, a class
or a spec, and converts it with `as_dimension_spec` before storing it: `gtx.domain`, `Domain`,
`as_field`, `zeros`, `as_connectivity`, `CartesianConnectivity`, `ConnectivityType`,
`FieldOffset`, `Index`, `IndexRange`, `scan_operator(axis=...)`, the `symbolic_domain_sizes`
of gtfn and the optimization arguments of DaCe. Nothing past this conversion handles classes.

The user-facing runtime objects give both views of a dimension, as a pair of accessors: a
class for users and a spec for GT4Py.

| Object                  | Class              | Spec                          |
| ----------------------- | ------------------ | ----------------------------- |
| `Domain`                | `dims`             | `dim_specs`                   |
| `Index`, `IndexRange`   | `dim`              | `dim_spec`                    |
| a connectivity          | `codomain`         | `codomain_spec`               |
| `CartesianConnectivity` | `domain_dim`       | `domain_dim_spec`             |
| `FieldOffset`           | `source`, `target` | `source_spec`, `target_specs` |
| a scan operator         | `axis`             | `axis_spec`                   |

A class accessor returns the declaring class, looked up in its loaded module by its
qualified name with `as_dimension_class`; nothing is imported. If the class cannot be found
there, e.g. it is local to a function or the spec has no module, `as_dimension_class`
creates a new class with this spec, which equals the declared one. `Domain.dims` is cached on
the domain and not pickled.

`codomain_spec` is a member of the `Connectivity` protocol, with a default that converts
`codomain`. Only a subclass of `Connectivity` inherits the default: a class that implements
the protocol structurally, without subclassing it, defines `codomain_spec` itself, or it is
neither a `Connectivity` nor a neighbor table.

### Equality and hashing by spec

Dimension classes compare and hash by their spec, so a dimension declared again (a re-run
notebook cell, an `importlib.reload`) equals the first declaration, and a field built before
the redeclaration works with a program declared after it, in embedded and compiled execution.
`is`, `isinstance` and `issubclass` still tell the two classes apart, as for any Python class;
code that compares dimensions uses `==`.

A class never equals its spec. The two have different interfaces (`K.dual` is a class,
`K.spec.dual` a string), so a class taken for its spec, or the reverse, would pass every
comparison and fail later, away from the missed conversion. Kept unequal, a missed conversion
fails the first comparison or lookup.

`Index` and `IndexRange` hold a spec and a value, and equal the pair `(dimension class, value)`
as a tuple. Unpacking one yields the class and the value. Neither is a tuple: they are generic
over the dimension class, `Index[I]`, and `IndexSelection[D]` is `Index[D] | IndexRange[D]`.

### Declaration rules

- The body is empty, apart from a docstring and `kind`: a dimension is what its spec holds,
  and a class created from a spec has nothing else.
- A dimension subclasses exactly one of `Dimension`, `CartesianDimension`,
  `CartesianAxisPoint` and `CartesianAxisEdge`, which are not dimensions themselves. It
  cannot derive from another dimension.
- A dimension class is frozen once declared: its `kind` and other attributes cannot be
  changed.
- A class local to a function is a dimension like any other: its qualified name
  (`f.<locals>.I`) is part of its spec and tag. So is the qualified name of a class nested in
  another class body (`Outer.Inner`).

### Cartesian axes and dual pairs

A Cartesian axis has positions at the integers and at the half-integers between them
(ADR 0026). Mesh locations have no such shifts; their neighbors come from connectivity tables.
Two metaclasses implement this: `DimensionMeta` gives every dimension its indexing, its
comparisons, `spec`, `tag` and display; its subclass `CartesianDimensionMeta` adds `+` and
`-` to the subclasses of `CartesianDimension`.

A `CartesianDimension` has integer shifts only. An axis with half-integer shifts is a **dual
pair** of a `CartesianAxisPoint` (the cells, or full levels) and a `CartesianAxisEdge` (the
faces, or half levels), which name each other:

```python
class KHalf(gtx.CartesianAxisEdge["K"], kind=gtx.DimensionKind.VERTICAL): ...


class K(gtx.CartesianAxisPoint[KHalf], kind=gtx.DimensionKind.VERTICAL): ...
```

The dimension declared first names the other by a string (`DualOf["K"]` is a readability alias
of `"K"`). Both are declared in the same module and with the same kind; the second declaration
checks the pair. `K.dual` is `KHalf` and `KHalf.dual` is `K`. `K + 1` stays on `K` and
`K + 0.5` moves to `KHalf`. A type checker rejects a half-integer shift on a Cartesian
dimension without a dual, and `Cell + 1` on a mesh location. `HasDual[X]` annotates either
dimension of a pair in generic code.

Declaring both dimensions of a pair, rather than deriving one from the other, gives each a
real, importable class with its own name and tag, so the pair needs no special encoding in
the spec, the IR or the generated code. The helpers `is_staggered`, `flip_staggered` and
`as_non_staggered` read the spec, and return a class for a class and a spec for a spec.

### No registry and no `copyreg`

Nothing is registered by tag. A class from a spec is found in its loaded module or created
(see above). A spec pickles as its fields; an `Index`, a `Domain` or a connectivity pickles
its specs; a module-level dimension class pickles by reference, as any Python class. So the
toolchain, the compile workers of ADR 0024 and the build cache never pickle a class: a
dimension declared in an interactive `__main__` (a notebook, the REPL, `python -c`) or in a
function reaches a compile worker without being importable there. Fingerprints use only the
spec.

### Generated names, offset-provider keys and the IR

The tag is the spelling of a dimension in the IR and, mangled, in generated code. A tag is not
a valid C++, DaCe or Python identifier, so the backends and the bindings escape it with
`gt4py.next.otf.codegen_utils.codegen_name`, injectively: `.`, `:`, `<`, `>` and `_` become
`_` and a letter (`mod:V2E.Local` becomes `mod_cV2E_dLocal`).

The offset provider is keyed by the tag of the local dimension of each neighbor connectivity,
and its `FieldOffset` is named with that tag:

```python
E2C = gtx.FieldOffset(E2CDim.tag, source=Cell, target=(Edge, E2CDim))
offset_provider = {E2CDim.tag: e2c_connectivity}
```

The keys of `symbolic_domain_sizes` are dimensions or tags.

The printed IR names each dimension by its qualified name and maps the name to the full
spelling in a header, from which `pretty_parser` builds the exact spec without importing
anything:

```
dim IDim = my.model.dims:IDimₕᵃ;
dim KDim = my.model.dims:KDimᵥᵃᵖ⇄KHalfDim;
dim KHalfDim = my.model.dims:KHalfDimᵥᵃᵉ⇄KDim;
```

The suffixes give the kind (`ₕ`, `ᵥ`, `ₗ`), a Cartesian axis (`ᵃ`), the role in a dual pair
(`ᵖ`, `ᵉ`) and, after `⇄`, the dual. Two different dimensions with one tag, e.g. a notebook
cell re-run with another `kind`, are rejected when a program is lowered.

### Display

The tag is identity and IR spelling, not a display name. User-facing diagnostics use the
qualified name: `str(I)` is `I[horizontal]`, an index prints as `I=3` and `str` of a domain
is `Domain(I=(0:4))`, while `repr(I)` and `repr` of a domain have the full tag and the kind
(`__main__:I[horizontal]`).

## Consequences

- **Cache fingerprints depend on module paths.** A dimension is fingerprinted by its spec, so
  moving a declaration to another module invalidates compiled artifacts. Re-running a cell
  that declares the same dimension reuses them, unless the spec changed.
- **A class accessor may create a class on each read.** For a dimension declared in a function
  or a spec without a module, there is no declared class to find, and every read of e.g.
  `domain.dims` or `index.dim` creates a new, equal class. GT4Py itself reads only specs.
- **Unpacking an index is untyped.** `dim, value = I(3)` gives `Any` for both, since a
  generic class cannot type the items of its iteration individually.

## Alternatives considered

- **Classes through the toolchain, with a registry and pickle reducers.** Every class is
  registered by its spec, a redeclaration returns the registered class, the toolchain creates
  and registers classes from specs, and `copyreg` pickles classes by spec. Classes then compare
  by identity, but the registry keeps every dimension class alive for the process, renaming a
  class raises, a dimension cannot be declared in a function (one tag would name the class of
  every call), and every helper shared by
  embedded execution and type inference handles classes. Storing specs keeps the toolchain
  independent of the classes.
- **A registry only in notebooks.** It would make a redeclared class identical to the first
  one where re-runs are common, but give a different equality in scripts and notebooks.
  Equality by spec gives the same result everywhere without a registry.
- **Equality on the unqualified `(name, kind)`.** Two dimensions declared independently in
  different modules under the same name would be one dimension.
- **An index as an instance of its dimension class** (`I(3)` an `I`, as members of an
  `enum.Enum`). The dimension class then holds per-index state and instance methods, and `I`
  annotates both a dimension (`type[I]`) and an index on it. A separate `Index[I]` keeps the
  class free of per-index state.

## References

- Resolves, without a plugin, the static-typing gap reported in #2503 (closed).
- Supersedes the `_Staggered` name-prefix encoding of
  [ADR 0026](0026-Staggered_Dimensions.md); its indexing convention is unchanged.
- Affects the build cache of [ADR 0023](0023-Fingerprinting.md) and the compile workers of
  [ADR 0024](0024-Compilation-Runners.md), which receive dimensions as specs.
