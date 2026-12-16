# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


from __future__ import annotations

import dataclasses
import enum
import functools
import sys
import types
import typing
from collections.abc import Iterable, Iterator, Sequence
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Final,
    ForwardRef,
    Generic,
    Literal,
    Optional,
    TypeAlias,
    TypeGuard,
    TypeVar,
    TypeVarTuple,
    Unpack,
    cast,
    overload,
)

from gt4py._core import definitions as core_defs
from gt4py.eve import utils
from gt4py.eve.type_definitions import StrEnum
from gt4py.next.common import ranges


if TYPE_CHECKING:
    from gt4py.next.common import connectivities, domains
else:
    # Higher layers, only needed when a `Dimension` operator is called (not seen by `tach`)
    # TODO(egparedes): decide in #2899 if the `Dimension` operators (`I + 1`, `I < 1`) are core
    #   functionality or an embedded implementation. In the latter case, register them lazily
    #   (as done for the fbuiltins) and remove this dependency.
    connectivities = utils.lazy_import_module(".connectivities")
    domains = utils.lazy_import_module(".domains")


DimT = TypeVar("DimT", bound="Dimension")  # , covariant=True)
DimT_co = TypeVar("DimT_co", bound="Dimension", covariant=True)
ShapeTs = TypeVarTuple("ShapeTs")


class Dims(tuple[Unpack[ShapeTs]]): ...


DimsT = TypeVar("DimsT", bound=Dims, covariant=True)


DomainDimT = TypeVar("DomainDimT", bound="Dimension")


Tag: TypeAlias = str


@enum.unique
class DimensionKind(StrEnum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    LOCAL = "local"

    def __str__(self) -> str:
        return self.value


_DIM_KIND_ORDER = {DimensionKind.HORIZONTAL: 0, DimensionKind.LOCAL: 1, DimensionKind.VERTICAL: 2}


@enum.unique
class CartesianRole(enum.StrEnum):
    """
    The role of a dimension in a dual pair of dimensions on one Cartesian axis (see ADR 0026).

    A `POINT` dimension indexes the cells (or full levels) of the axis and an `EDGE` dimension
    the faces (or half levels) between them. The edge with index `i` sits half a cell below the
    point with index `i`.
    """

    POINT = "point"
    EDGE = "edge"


@dataclasses.dataclass(frozen=True, repr=False, slots=True)
class DimensionSpec:
    """
    A dimension as GT4Py stores and processes it: an immutable value.

    Two specs are the same dimension exactly when all their fields are equal.

    Attributes:
        value: The name of the dimension, the qualified name of the class declaring it. It is
            the spelling of the dimension in the IR and, sanitized, in generated code.
        kind: The kind of the dimension.
        module: The module of the class declaring the dimension, or `""` for a spec built
            without a class.
        is_cartesian_axis: Whether the dimension lies on a Cartesian axis.
        cartesian_role: The role of the dimension in a dual pair, if it belongs to one.
        dual: The `value` of the other dimension of the dual pair, which has the same `module`
            and `kind`, if the dimension belongs to one.
    """

    value: str
    kind: DimensionKind = DimensionKind.HORIZONTAL
    module: str = ""
    is_cartesian_axis: bool = False
    cartesian_role: Optional[CartesianRole] = None
    dual: Optional[str] = None
    # The hash of the fields, computed once: specs are dictionary keys and compared on the hot
    # paths of embedded execution. It is not pickled (see `__reduce__`) since string hashes
    # differ between processes, and not fingerprinted (see `gt4py.next.fingerprinting`).
    _hash: int = dataclasses.field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if (self.cartesian_role is None) != (self.dual is None):
            raise ValueError(
                f"Dimension '{self.value}' must give both 'cartesian_role' and 'dual' or neither."
            )
        if self.cartesian_role is not None and not self.is_cartesian_axis:
            raise ValueError(
                f"Dimension '{self.value}' has a 'cartesian_role' but is not a Cartesian axis."
            )
        if self.dual == self.value:
            raise ValueError(f"Dimension '{self.value}' cannot be its own dual.")
        if self.is_cartesian_axis and self.kind is DimensionKind.LOCAL:
            raise ValueError(
                f"Dimension '{self.value}' is a Cartesian axis and cannot have kind 'local'."
            )
        object.__setattr__(self, "_hash", hash(self._fields()))

    def __reduce__(self) -> tuple[type[DimensionSpec], tuple[Any, ...]]:
        return (DimensionSpec, self._fields())

    def __repr__(self) -> str:
        optional = "".join(
            f", {name}={getattr(self, name)!r}"
            for name, default in _OPTIONAL_SPEC_FIELDS.items()
            if getattr(self, name) != default
        )
        return f"DimensionSpec(value={self.value!r}, kind={self.kind!r}{optional})"

    def __str__(self) -> str:
        return f"{self.value}[{self.kind}]"

    @property
    def tag(self) -> Tag:
        """
        The identity string of the dimension: `module:value`, with exactly one colon.

        The module part is empty for a spec without module. The tag names the dimension in the
        IR and, mangled by `gt4py.next.otf.codegen_utils.codegen_name`, in generated code.

        Examples:
            >>> DimensionSpec("IDim", module="pkg.grid").tag
            'pkg.grid:IDim'
            >>> DimensionSpec("IDim").tag
            ':IDim'
        """
        return f"{self.module}:{self.value}"

    # NOTE: `__getitem__` takes integers, which would make a spec iterable through the sequence
    # protocol (indices 0, 1, 2, ...): `list(I)` would never end.
    __iter__: ClassVar[None] = None

    def __call__(self, val: int) -> Index[Any]:
        return Index(self, val)

    def __getitem__(
        self, key: IntIndex | slice[IntIndex | None, IntIndex | None, None], /
    ) -> IndexRange[Any]:
        """
        Select a range on this dimension, in absolute coordinates.

        `I[3]` is the range of the single index `3` and `I[3:5]` the range `[3, 5)`. A missing
        bound is open: indexing a field with it extends to the field's own bound. A negative
        bound is an absolute coordinate, not counted from the end.

        Raises:
            TypeError: If the key is not an integer or a slice of integers or `None` without a
                step.

        Examples:
            >>> I = DimensionSpec("I", is_cartesian_axis=True)
            >>> print(I[3], I[0:10])
            I=(3:4) I=(0:10)
            >>> I[5:].value
            UnitRange(5, Infinity.POSITIVE)
            >>> I[0:2] == IndexRange(I, ranges.UnitRange(0, 2))
            True
        """
        if isinstance(key, slice):
            start, stop = key.start, key.stop
            if key.step is None and all(
                b is None or _is_strict_int_index(b) for b in (start, stop)
            ):
                # `UnitRange` turns the bounds into `int`s
                return IndexRange(
                    self,
                    ranges.UnitRange(
                        ranges.Infinity.NEGATIVE if start is None else start,
                        ranges.Infinity.POSITIVE if stop is None else stop,
                    ),
                )
        elif _is_strict_int_index(key):
            # an `int`, so that `key + 1` cannot overflow a NumPy integer
            key = int(key)
            return IndexRange(self, ranges.UnitRange(key, key + 1))
        raise TypeError(
            f"'{self.value}[...]' takes an integer ('{self.value}[3]') or a slice"
            f" of integers without a step ('{self.value}[0:10]', '{self.value}[5:]'),"
            f" got {key!r}."
        )

    def __add__(self, offset: int | float) -> connectivities.Connectivity:
        if not self.is_cartesian_axis:
            raise _no_index_arithmetic_error(self)
        return connectivities.connectivity_for_cartesian_shift(self, offset)

    def __sub__(self, offset: int | float) -> connectivities.Connectivity:
        return self + (-offset)

    def __gt__(self, value: core_defs.IntegralScalar) -> domains.Domain:
        return domains.Domain(
            dims=(self,), ranges=(ranges.UnitRange(value + 1, ranges.Infinity.POSITIVE),)
        )

    def __ge__(self, value: core_defs.IntegralScalar) -> domains.Domain:
        return domains.Domain(
            dims=(self,), ranges=(ranges.UnitRange(value, ranges.Infinity.POSITIVE),)
        )

    def __lt__(self, value: core_defs.IntegralScalar) -> domains.Domain:
        return domains.Domain(
            dims=(self,), ranges=(ranges.UnitRange(ranges.Infinity.NEGATIVE, value),)
        )

    def __le__(self, value: core_defs.IntegralScalar) -> domains.Domain:
        return domains.Domain(
            dims=(self,), ranges=(ranges.UnitRange(ranges.Infinity.NEGATIVE, value + 1),)
        )

    def _fields(self) -> tuple[Any, ...]:
        return (
            self.value,
            self.kind,
            self.module,
            self.is_cartesian_axis,
            self.cartesian_role,
            self.dual,
        )

    @overload  # type: ignore[override]  # incompatible with supertype `object.__eq__` which returns `bool`.
    def __eq__(self, value: DimensionSpec) -> bool: ...
    @overload
    def __eq__(self, value: core_defs.IntegralScalar) -> domains.Domain: ...
    def __eq__(self, value: DimensionSpec | core_defs.IntegralScalar) -> bool | domains.Domain:
        if isinstance(value, DimensionSpec):
            return self is value or (
                self._hash == value._hash
                and self.value == value.value
                and self.kind == value.kind
                and self.module == value.module
                and self.is_cartesian_axis == value.is_cartesian_axis
                and self.cartesian_role == value.cartesian_role
                and self.dual == value.dual
            )
        if isinstance(value, core_defs.INTEGRAL_TYPES):
            return domains.Domain(dims=(self,), ranges=(ranges.UnitRange(value, value + 1),))
        # This will fallback to default identity comparison if reflection also returns `NotImplemented`,
        # which does identity comparison, see https://docs.python.org/3/reference/datamodel.html#object.__eq__.
        return NotImplemented

    @overload  # type: ignore[override]  # incompatible with supertype `object.__ne__` which returns `bool`.
    def __ne__(self, value: DimensionSpec) -> bool: ...
    @overload
    def __ne__(self, value: core_defs.IntegralScalar) -> domains.Domain: ...
    def __ne__(self, value: DimensionSpec | core_defs.IntegralScalar) -> bool | domains.Domain:
        if isinstance(value, DimensionSpec):
            return not self == value
        if isinstance(value, core_defs.INTEGRAL_TYPES):
            raise NotImplementedError(
                "'Dimension.__ne__' with an integer value produces two disjoint domains, "
                "which is not supported. Use 'concat_where(dim < value, ...) "
                "concat_where(dim > value, ...)' to express the condition, see ADR 22."
            )
        return NotImplemented

    def __hash__(self) -> int:
        return self._hash


# The fields of `DimensionSpec` that its `repr` shows only when they differ from their default.
_OPTIONAL_SPEC_FIELDS: Final = {
    "module": "",
    "is_cartesian_axis": False,
    "cartesian_role": None,
    "dual": None,
}


# The names a dimension declaration may have in its class body, besides those Python sets.
_DECLARATION_NAMES: Final = frozenset(
    {
        "kind",
        "__module__",
        "__qualname__",
        "__doc__",
        "__firstlineno__",
        "__static_attributes__",
        "__classdictcell__",
        "__orig_bases__",
        "__type_params__",
    }
)


def _declaration_base_error(cls: DimensionMeta) -> TypeError:
    return TypeError(
        f"'{cls.__qualname__}' is a base class for declaring dimensions, not a dimension."
    )


class DimensionMeta(type):
    """
    Metaclass of all dimension classes: their spec and the operators of a dimension.

    A dimension class is a handle for its `DimensionSpec`, which it builds once at its
    declaration and which is what GT4Py stores and processes. Dimension classes compare and hash
    by their spec, so that a dimension declared again (e.g. in a re-run notebook cell) equals the
    first declaration; a class never equals a spec. With an integer, the ordering operators and
    `==` build a `Domain`, and `!=` raises `NotImplementedError`. A dimension class is frozen
    once declared.
    """

    kind: DimensionKind

    # The spec of a dimension, `None` for the classes dimensions are declared from.
    _gt_dimension_spec_: Optional[DimensionSpec]

    # NOTE: `__getitem__` takes integers, which would make a dimension iterable through the
    # sequence protocol (indices 0, 1, 2, ...): `list(I)` would never end.
    __iter__: ClassVar[None] = None

    def __new__(
        mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any], /, **kwargs: Any
    ) -> DimensionMeta:
        # NOTE: a dimension is what its spec holds, and a class built from a spec has nothing else.
        if namespace.get("__module__") != __name__:
            if "tag" in namespace:
                raise TypeError(
                    f"'{namespace.get('__qualname__', name)}' sets 'tag' in its class body, which"
                    " has no effect: a dimension's tag is its qualified Python name. Rename the"
                    " class instead."
                )
            if extra := namespace.keys() - _DECLARATION_NAMES:
                hint = (
                    " ('__classcell__' comes from a use of '__class__' or 'super()')"
                    if "__classcell__" in extra
                    else ""
                )
                raise TypeError(
                    f"Dimension '{name}' declares {', '.join(sorted(map(repr, extra)))}{hint}:"
                    " the body of a dimension class must be empty, apart from a docstring and"
                    " 'kind'."
                )
        return super().__new__(mcs, name, bases, namespace, **kwargs)

    def __init__(
        cls, name: str, bases: tuple[type, ...], namespace: dict[str, Any], /, **kwargs: Any
    ) -> None:
        super().__init__(name, bases, namespace, **kwargs)
        type.__setattr__(cls, "_gt_frozen_", True)  # in the own `__dict__` of the class only

    if not TYPE_CHECKING:
        # Hidden from type checkers: a visible `__setattr__` on the metaclass makes them accept
        # assignments to any class attribute.
        def __setattr__(cls, name: str, value: Any) -> None:
            if cls.__dict__.get("_gt_frozen_"):
                raise AttributeError(
                    f"Dimension '{cls.__qualname__}' cannot be changed after its declaration,"
                    f" cannot set '{name}'."
                )
            super().__setattr__(name, value)

        def __delattr__(cls, name: str) -> None:
            if cls.__dict__.get("_gt_frozen_"):
                raise AttributeError(
                    f"Dimension '{cls.__qualname__}' cannot be changed after its declaration,"
                    f" cannot delete '{name}'."
                )
            super().__delattr__(name)

        # Index arithmetic belongs to the dimensions on a Cartesian axis (see
        # `CartesianDimensionMeta`): hidden from the type checkers, which then reject it on any
        # other dimension. The spec raises for a dimension that is not on a Cartesian axis.
        def __add__(cls, offset: int | float) -> connectivities.Connectivity:
            return cls.spec + offset

        def __sub__(cls, offset: int | float) -> connectivities.Connectivity:
            return cls.spec - offset

    @property
    def spec(cls) -> DimensionSpec:
        """
        The spec of the dimension: what GT4Py stores and processes for it.

        Raises:
            TypeError: If this is one of the classes dimensions are declared from.
        """
        if (spec := cls._gt_dimension_spec_) is None:
            raise _declaration_base_error(cls)
        return spec

    @property
    def tag(cls) -> Tag:
        """The identity string of the dimension, see `DimensionSpec.tag`."""
        return cls.spec.tag

    def __repr__(cls) -> str:
        if cls._gt_dimension_spec_ is None:
            return type.__repr__(cls)
        return f"{cls.tag}[{cls.kind}]"

    def __str__(cls) -> str:
        # the unqualified name, for readable diagnostics; `repr` has the full tag
        if cls._gt_dimension_spec_ is None:
            return type.__repr__(cls)
        return f"{cls.__qualname__}[{cls.kind}]"

    # NOTE: the self-types below are not supertypes of the metaclass. mypy applies them at the
    # call sites, but rejects the definitions, hence the suppressions.
    def __getitem__[D: Dimension](  # type: ignore[misc]
        cls: type[D], key: IntIndex | slice[IntIndex | None, IntIndex | None, None], /
    ) -> IndexRange[D]:
        """
        Select a range on this dimension, in absolute coordinates, see `DimensionSpec.__getitem__`.

        On the generic classes dimensions are declared from, it is the subscription of the
        generic class, e.g. `CartesianAxisPoint["KHalf"]`.
        """
        if (spec := cls._gt_dimension_spec_) is None:
            if cls.__type_params__:
                # A generic class: not `cls.__class_getitem__`, which caches the subscription by
                # equality, and so would give the dual of an earlier, equal declaration.
                return types.GenericAlias(cls, key)  # type: ignore[return-value]
            raise _declaration_base_error(cls)
        return spec[key]

    # TODO(egparedes): the comparison operators that build a `Domain` from an integer (`>`, `>=`,
    #   `<`, `<=` and `==` below) might disappear in the future in favour of the direct
    #   index-range notation, e.g. `I[1:]` and `I[:5]`.
    def __gt__(cls, value: core_defs.IntegralScalar) -> domains.Domain:
        return cls.spec > value

    def __ge__(cls, value: core_defs.IntegralScalar) -> domains.Domain:
        return cls.spec >= value

    def __lt__(cls, value: core_defs.IntegralScalar) -> domains.Domain:
        return cls.spec < value

    def __le__(cls, value: core_defs.IntegralScalar) -> domains.Domain:
        return cls.spec <= value

    @overload  # type: ignore[override]  # incompatible with `type.__eq__`, which returns `bool`.
    def __eq__(cls, value: DimensionMeta) -> bool: ...
    @overload
    def __eq__(cls, value: core_defs.IntegralScalar) -> domains.Domain: ...
    def __eq__(cls, value: DimensionMeta | core_defs.IntegralScalar) -> bool | domains.Domain:
        if isinstance(value, DimensionMeta):
            if cls._gt_dimension_spec_ is None or value._gt_dimension_spec_ is None:
                return cls is value
            return cls._gt_dimension_spec_ == value._gt_dimension_spec_
        if isinstance(value, core_defs.INTEGRAL_TYPES):
            return cls.spec == value
        return NotImplemented

    @overload  # type: ignore[override]  # incompatible with `type.__ne__`, which returns `bool`.
    def __ne__(cls, value: DimensionMeta) -> bool: ...
    @overload
    def __ne__(cls, value: core_defs.IntegralScalar) -> domains.Domain: ...
    def __ne__(cls, value: DimensionMeta | core_defs.IntegralScalar) -> bool | domains.Domain:
        if isinstance(value, DimensionMeta):
            return not cls == value
        if isinstance(value, core_defs.INTEGRAL_TYPES):
            return cls.spec != value
        return NotImplemented

    def __hash__(cls) -> int:
        if (spec := cls._gt_dimension_spec_) is None:
            return type.__hash__(cls)
        return hash(spec)


class CartesianDimensionMeta(DimensionMeta):
    """
    Metaclass of the dimensions on a Cartesian axis: index arithmetic.

    Adds `I + 1` and `I - 0.5` to what every dimension has.
    """

    if TYPE_CHECKING:
        # Defined for all dimensions in `DimensionMeta`, see there. An integer shift on any
        # Cartesian axis, a half shift only on a dimension of a dual pair. The self-types are
        # not supertypes of the metaclass: mypy applies them at the call sites, but rejects
        # the definitions, hence the suppressions.
        @overload
        def __add__(cls, offset: int) -> connectivities.Connectivity: ...
        @overload
        def __add__(  # type: ignore[misc]
            cls: type[HasDual[Any]], offset: float
        ) -> connectivities.Connectivity: ...
        def __add__(cls, offset: int | float) -> connectivities.Connectivity: ...

        @overload
        def __sub__(cls, offset: int) -> connectivities.Connectivity: ...
        @overload
        def __sub__(  # type: ignore[misc]
            cls: type[HasDual[Any]], offset: float
        ) -> connectivities.Connectivity: ...
        def __sub__(cls, offset: int | float) -> connectivities.Connectivity: ...


class Dimension(metaclass=DimensionMeta):
    """
    The base of all dimensions. A concrete dimension is a *subclass*, which is never instantiated.

    A dimension class is a handle for its spec (see `DimensionSpec`), which GT4Py stores and
    processes in its place. `tag`, its qualified Python name with its module, is how a dimension
    is spelled in the IR. Calling a dimension makes an `Index` on it and subscripting it an
    `IndexRange`. Annotate a dimension as `type[Dimension]`.

    Examples:
        >>> class Cell(Dimension): ...
        >>> class K(CartesianDimension, kind=DimensionKind.VERTICAL): ...
        >>> str(Cell), K.kind
        ('Cell[horizontal]', <DimensionKind.VERTICAL: 'vertical'>)

        `repr` spells the full tag, `module:qualname`, then the kind. In a doctest the module is
        the one the docstring belongs to:

        >>> Cell
        gt4py.next.common.dimensions:Cell[horizontal]
        >>> Cell.spec
        DimensionSpec(value='Cell', kind=<DimensionKind.HORIZONTAL: 'horizontal'>, module='gt4py.next.common.dimensions')

        A dimension is its spec: declaring it again, e.g. in a re-run notebook cell, gives a class
        equal to the first one. A class never equals a spec.

        >>> old_Cell = Cell
        >>> class Cell(Dimension): ...
        >>> old_Cell == Cell, old_Cell is Cell, Cell == Cell.spec
        (True, False, False)
    """

    _gt_declaration_base_: ClassVar[bool] = True
    _gt_dimension_spec_: ClassVar[Optional[DimensionSpec]] = None

    kind: ClassVar[DimensionKind] = DimensionKind.HORIZONTAL

    if TYPE_CHECKING:

        def __new__[D: Dimension](cls: type[D], value: int) -> Index[D]: ...  # type: ignore[misc]  # `I(3)` builds an `Index`, not an instance.

    else:

        def __new__(cls, *args: Any, **kwargs: Any) -> Index[Any]:
            if (spec := cls._gt_dimension_spec_) is None:
                raise _declaration_base_error(cls)
            return Index(spec, *args, **kwargs)

    def __init_subclass__(
        cls,
        /,
        kind: Optional[DimensionKind] = None,
        _spec: Optional[DimensionSpec] = None,
        **kwargs: Any,
    ) -> None:
        super().__init_subclass__(**kwargs)
        if cls.__dict__.get("_gt_declaration_base_", False):
            return
        if cls.__module__ == "__mp_main__":
            # The name of a script's `__main__` in a `multiprocessing` spawn worker: the tag and
            # fingerprint must be the same as in the parent process.
            type.__setattr__(cls, "__module__", "__main__")
        if not (len(cls.__bases__) == 1 and cls.__bases__[0] in _DECLARATION_BASES):
            # A dimension is what its spec holds: other bases would add to it.
            raise TypeError(
                f"'{cls.__qualname__}' must subclass exactly one of 'Dimension',"
                " 'CartesianDimension', 'CartesianAxisPoint' and 'CartesianAxisEdge': a dimension"
                " cannot derive from another dimension or from other classes."
            )
        is_cartesian_axis = issubclass(cls, CartesianDimension)
        if isinstance(cls, CartesianDimensionMeta) != is_cartesian_axis:
            raise TypeError(
                f"'{cls.__qualname__}' has the metaclass of the dimensions on a Cartesian axis but"
                " does not derive from 'CartesianDimension': declare it with 'CartesianDimension'."
            )
        if _spec is None:
            if kind is not None and "kind" in cls.__dict__:
                raise TypeError(
                    f"'{cls.__qualname__}' gives its kind twice, as a class keyword and in its body."
                )
            dim_kind = DimensionKind(cls.kind if kind is None else kind)
            if dim_kind is DimensionKind.LOCAL and is_cartesian_axis:
                raise TypeError(
                    f"'{cls.__qualname__}' is a Cartesian axis and cannot have kind 'local'."
                )
            type.__setattr__(cls, "kind", dim_kind)
            role, dual_name, dual = _declared_dual(cls)
            _spec = DimensionSpec(
                value=cls.__qualname__,
                kind=dim_kind,
                module=cls.__module__,
                is_cartesian_axis=is_cartesian_axis,
                cartesian_role=role,
                dual=dual_name,
            )
            if dual is not None:
                # `type.__setattr__`: the dual is frozen
                type.__setattr__(cls, "_gt_dual_", dual)
                type.__setattr__(dual, "_gt_dual_", cls)
        else:
            # a class made for a spec, see `as_dimension_class`
            assert _spec.is_cartesian_axis == is_cartesian_axis
            type.__setattr__(cls, "kind", _spec.kind)
        type.__setattr__(cls, "_gt_dimension_spec_", _spec)


class CartesianDimension(Dimension, metaclass=CartesianDimensionMeta):
    """
    A dimension on a Cartesian axis: index arithmetic.

    Mesh locations (vertices, edges, cells) and index spaces without geometry subclass
    `Dimension` directly. A `CartesianDimension` has integer shifts only. An axis with half-cell
    shifts is a dual pair of a `CartesianAxisPoint` and a `CartesianAxisEdge`.

    Examples:
        >>> class I(CartesianDimension): ...
        >>> (I + 1).codomain == I
        True

        A mesh location is not an axis, and an axis without a dual has no half shifts:

        >>> class Cell(Dimension): ...
        >>> Cell + 1  # doctest: +ELLIPSIS
        Traceback (most recent call last):
            ...
        TypeError: 'Cell' is not a Cartesian axis: ...
        >>> I + 0.5  # doctest: +ELLIPSIS
        Traceback (most recent call last):
            ...
        TypeError: 'I' is a Cartesian axis without a declared dual and cannot be staggered: ...
    """

    _gt_declaration_base_: ClassVar[bool] = True


#: A readability alias for the dual in a declaration: `CartesianAxisPoint[DualOf["KHalf"]]` is
#: `CartesianAxisPoint["KHalf"]`.
type DualOf[X] = X


class _Dual:
    """Class-level descriptor: `<Dim>.dual` is the class of the other dimension of the dual pair."""

    def __get__[X: CartesianAxisPoint[Any] | CartesianAxisEdge[Any]](
        self, obj: object, owner: type[HasDual[X]]
    ) -> type[X]:
        spec = owner.spec  # raises for the classes dimensions are declared from
        if (dual := owner.__dict__.get("_gt_dual_")) is None:
            raise TypeError(
                f"The dual '{spec.dual}' of dimension '{owner.__qualname__}' has not been declared."
            )
        return dual


class HasDual[X: CartesianAxisPoint[Any] | CartesianAxisEdge[Any]](CartesianDimension):
    """
    Either dimension of a dual pair on a Cartesian axis: "a dimension whose dual is `X`".

    Use it in generic code that works in both directions, e.g.
    `def dual[X: CartesianAxisPoint[Any] | CartesianAxisEdge[Any]](f: Field[HasDual[X]]) -> Field[X]`.
    """

    _gt_declaration_base_: ClassVar[bool] = True

    #: The other dimension of the dual pair.
    dual = _Dual()


class CartesianAxisPoint[X: CartesianAxisEdge[Any]](HasDual[X]):
    """
    The points (cells, or full levels) of a Cartesian axis whose dual is the edge dimension `X`.

    A dual pair is declared by naming each other, in the same module and with the same kind. The
    dimension declared first names the second as a string (see `DualOf`). The edge with index `i`
    sits half a cell below the point with index `i` (see ADR 0026).

    Examples:
        >>> class KHalf(CartesianAxisEdge["K"], kind=DimensionKind.VERTICAL): ...
        >>> class K(CartesianAxisPoint[KHalf], kind=DimensionKind.VERTICAL): ...
        >>> K.dual is KHalf, KHalf.dual is K
        (True, True)
        >>> (K + 0.5).codomain == KHalf, flip_staggered(K.spec) == KHalf.spec
        (True, True)
    """

    _gt_declaration_base_: ClassVar[bool] = True


class CartesianAxisEdge[X: CartesianAxisPoint[Any]](HasDual[X]):
    """
    The edges (faces, or half levels) of a Cartesian axis whose dual is the point dimension `X`.

    See `CartesianAxisPoint`.
    """

    _gt_declaration_base_: ClassVar[bool] = True


_DECLARATION_BASES: Final = (Dimension, CartesianDimension, CartesianAxisPoint, CartesianAxisEdge)


def _declared_dual(
    cls: type[Dimension],
) -> tuple[Optional[CartesianRole], Optional[str], Optional[type[Dimension]]]:
    """
    Return the role, the dual's qualified name and the dual's class (if declared) of `cls`.

    The dual is the argument of the `CartesianAxisPoint[...]` or `CartesianAxisEdge[...]` base of
    `cls`: a class, or the name of a class in the same scope as `cls`, declared later.
    """
    declared_as: type[HasDual[Any]]
    dual_base: type[HasDual[Any]]
    if issubclass(cls, CartesianAxisPoint):
        role, declared_as, dual_base = CartesianRole.POINT, CartesianAxisPoint, CartesianAxisEdge
    elif issubclass(cls, CartesianAxisEdge):
        role, declared_as, dual_base = CartesianRole.EDGE, CartesianAxisEdge, CartesianAxisPoint
    else:
        return None, None, None

    arg: Any = None
    for base in cls.__dict__.get("__orig_bases__", ()):
        if typing.get_origin(base) is declared_as:
            (arg,) = typing.get_args(base)
            if typing.get_origin(arg) is DualOf:
                (arg,) = typing.get_args(arg)
    if isinstance(arg, str):
        arg = ForwardRef(arg)

    if isinstance(arg, ForwardRef):
        scope = cls.__qualname__.rpartition(".")[0]
        name = arg.__forward_arg__
        dual_name = f"{scope}.{name}" if scope else name
        # A dual declared earlier and named by a string is checked as if named by its class.
        # Otherwise the dual is declared later, names this class and checks the pair then.
        if (arg := _find_declared(cls.__module__, dual_name)) is None:
            return role, dual_name, None
        if _find_declared(cls.__module__, cls.__qualname__) is not None:
            # A redeclaration, e.g. a re-run notebook cell: the dual found may be a stale one,
            # about to be declared again as well. A dual that does not match is then taken as
            # declared later, which checks the pair against this declaration.
            try:
                return _checked_dual(cls, role, declared_as, dual_base, arg)
            except TypeError:
                return role, dual_name, None
    return _checked_dual(cls, role, declared_as, dual_base, arg)


def _checked_dual(
    cls: type[Dimension],
    role: CartesianRole,
    declared_as: type[Dimension],
    dual_base: type[Dimension],
    arg: Any,
) -> tuple[CartesianRole, str, type[Dimension]]:
    """Check that `arg` is a dual of `cls` and return the role, the dual's name and class."""
    if not isinstance(arg, DimensionMeta) or arg._gt_dimension_spec_ is None:
        raise TypeError(
            f"'{cls.__qualname__}' must name its dual, a dimension declared as"
            f" '{dual_base.__name__}': '{declared_as.__name__}[<dual>]', got {arg!r}."
        )
    dual_spec = arg._gt_dimension_spec_
    if not issubclass(arg, dual_base):
        raise TypeError(
            f"'{cls.__qualname__}' is a '{declared_as.__name__}': its dual must be a"
            f" '{dual_base.__name__}', got '{arg.__qualname__}'."
        )
    if dual_spec.module != cls.__module__:
        raise TypeError(
            f"'{cls.__qualname__}' and its dual '{arg.__qualname__}' must be declared in the same"
            f" module, got '{cls.__module__}' and '{dual_spec.module}'."
        )
    if dual_spec.kind != cls.kind:
        raise TypeError(
            f"'{cls.__qualname__}' and its dual '{arg.__qualname__}' must have the same kind,"
            f" got '{cls.kind}' and '{dual_spec.kind}'."
        )
    if dual_spec.dual != cls.__qualname__:
        raise TypeError(
            f"'{arg.__qualname__}' is declared as the dual of '{dual_spec.dual}', not of"
            f" '{cls.__qualname__}'."
        )
    return role, arg.__qualname__, arg


#: A dimension as users give it to GT4Py: a dimension class, or a spec.
DimensionLike: TypeAlias = DimensionSpec | type[Dimension]


def is_dimension_like(obj: object) -> TypeGuard[DimensionLike]:
    """Return whether `obj` is a dimension class or a spec (or a class dimensions are declared from)."""
    return isinstance(obj, (DimensionSpec, DimensionMeta))


def as_dimension_spec(dim: DimensionLike) -> DimensionSpec:
    """
    Return the spec of `dim`, a dimension class or a spec.

    This is the conversion of a dimension given by users to what GT4Py stores and processes.

    Raises:
        TypeError: If `dim` is neither a dimension class nor a spec.

    Examples:
        >>> class Cell(Dimension): ...
        >>> as_dimension_spec(Cell) == Cell.spec, as_dimension_spec(Cell.spec) == Cell.spec
        (True, True)
    """
    if isinstance(dim, DimensionSpec):
        return dim
    if isinstance(dim, DimensionMeta):
        return dim.spec
    raise TypeError(f"Expected a dimension, got '{dim!r}'.")


def _find_declared(module: str, qualname: str) -> Optional[DimensionMeta]:
    """Return the dimension class `qualname` in the loaded `module`, if any, without importing."""
    obj: Any = sys.modules.get(module)
    for name in qualname.split("."):
        # `vars`, not `getattr`, which may import (a module `__getattr__`)
        obj = vars(obj).get(name) if hasattr(obj, "__dict__") else None
    return obj if isinstance(obj, DimensionMeta) else None


def as_dimension_class(spec: DimensionSpec) -> type[Dimension]:
    """
    Return a dimension class with the spec `spec`.

    That is the class declaring it, if its module is loaded and the class can be found in it by
    its qualified name; the module is not imported. Otherwise, e.g. for a function-local class or
    a spec built without a class, a new class with this spec, which is equal to the declared one.
    A new class of a dual pair gets the class of its dual, declared or new, as `dual`.

    Examples:
        >>> class Cell(Dimension): ...
        >>> as_dimension_class(DimensionSpec("Cell", module="my.mesh"))
        my.mesh:Cell[horizontal]
    """
    if (declared := _find_declared(spec.module, spec.value)) is not None and (
        declared._gt_dimension_spec_ == spec
    ):
        return cast(type[Dimension], declared)
    cls = _new_dimension_class(spec)
    if spec.cartesian_role is not None:
        dual_spec = flip_staggered(spec)
        dual = _find_declared(dual_spec.module, dual_spec.value)
        if dual is None or dual._gt_dimension_spec_ != dual_spec:
            dual = _new_dimension_class(dual_spec)
            type.__setattr__(dual, "_gt_dual_", cls)
        type.__setattr__(cls, "_gt_dual_", dual)
    return cls


def _new_dimension_class(spec: DimensionSpec) -> type[Dimension]:
    if spec.cartesian_role is CartesianRole.POINT:
        base: type[Dimension] = CartesianAxisPoint
    elif spec.cartesian_role is CartesianRole.EDGE:
        base = CartesianAxisEdge
    elif spec.is_cartesian_axis:
        base = CartesianDimension
    else:
        base = Dimension
    return cast(
        type[Dimension],
        types.new_class(
            spec.value.rpartition(".")[2],
            (base,),
            {"_spec": spec},
            lambda ns: ns.update(__module__=spec.module, __qualname__=spec.value),
        ),
    )


def is_staggered(dim: DimensionLike) -> bool:
    """Return whether `dim` is the edge dimension of a dual pair, i.e. a staggered dimension."""
    return as_dimension_spec(dim).cartesian_role is CartesianRole.EDGE


def _no_index_arithmetic_error(dim: DimensionSpec) -> TypeError:
    return TypeError(
        f"'{dim.value}' is not a Cartesian axis: only a dimension declared as"
        " 'CartesianDimension', 'CartesianAxisPoint' or 'CartesianAxisEdge' has index arithmetic."
    )


def _not_staggerable_error(dim: DimensionSpec) -> TypeError:
    return TypeError(
        f"'{dim.value}' is not a Cartesian axis and cannot be staggered: only a dimension"
        " declared as 'CartesianAxisPoint' or 'CartesianAxisEdge' has a dual."
    )


@overload
def flip_staggered(dim: DimensionSpec) -> DimensionSpec: ...
@overload
def flip_staggered(dim: type[Dimension]) -> type[Dimension]: ...
def flip_staggered(dim: DimensionLike) -> DimensionSpec | type[Dimension]:
    """
    Return the dual of `dim`: the other dimension of its dual pair.

    The dual of a class is a class (see `as_dimension_class`), and the dual of a spec a spec.

    Raises:
        TypeError: If `dim` does not belong to a dual pair.
    """
    if isinstance(dim, DimensionMeta):
        dual_spec = flip_staggered(dim.spec)
        declared = dim.__dict__.get("_gt_dual_")
        return declared if declared is not None else as_dimension_class(dual_spec)
    if not dim.is_cartesian_axis:
        raise _not_staggerable_error(dim)
    if dim.cartesian_role is None or dim.dual is None:
        raise TypeError(
            f"'{dim.value}' is a Cartesian axis without a declared dual and cannot be staggered:"
            " declare it as one of a dual pair of 'CartesianAxisPoint' and 'CartesianAxisEdge'."
        )
    return DimensionSpec(
        value=dim.dual,
        kind=dim.kind,
        module=dim.module,
        is_cartesian_axis=True,
        cartesian_role=(
            CartesianRole.POINT if dim.cartesian_role is CartesianRole.EDGE else CartesianRole.EDGE
        ),
        dual=dim.value,
    )


@overload
def as_non_staggered(dim: DimensionSpec) -> DimensionSpec: ...
@overload
def as_non_staggered(dim: type[Dimension]) -> type[Dimension]: ...
def as_non_staggered(dim: DimensionLike) -> DimensionSpec | type[Dimension]:
    """
    Return the point dimension of the dual pair of `dim` (`dim` itself if not an edge dimension).

    A class gives a class, and a spec a spec, as in `flip_staggered`.
    """
    if is_staggered(dim):
        return flip_staggered(dim)
    return dim


def cartesian_shift(dim: DimensionSpec, offset: int | float) -> tuple[int, DimensionSpec]:
    """
    Return the integral index offset and the codomain of shifting `dim` by `offset`.

    An integer `offset` shifts within `dim` (the codomain stays `dim`). A half-integer `offset`
    (fractional part `0.5`) shifts to the dual of `dim` (the codomain becomes
    `flip_staggered(dim)`), which requires `dim` to belong to a dual pair.

    The half-integer case encodes the convention that an edge index sits half a cell *below*
    the point index with the same value (see ADR 0026): `IHalf(0)` is the edge below `I(0)`.
    Because of this asymmetry, shifting out of a point dimension needs a `+1` index correction
    that shifting out of an edge dimension does not, e.g. `I + 0.5` maps `I(i)` to `IHalf(i+1)`
    (position `i+½`) while `IHalf + 0.5` maps `IHalf(i)` to `I(i)`.

    Examples:
        >>> I = DimensionSpec(
        ...     "I", is_cartesian_axis=True, cartesian_role=CartesianRole.POINT, dual="IHalf"
        ... )
        >>> IHalf = flip_staggered(I)
        >>> cartesian_shift(I, 2) == (2, I)
        True
        >>> cartesian_shift(I, 0.5) == (1, IHalf)
        True
        >>> cartesian_shift(IHalf, 0.5) == (0, I)
        True
    """
    integral_offset, staggered_offset = divmod(offset, 1)
    if staggered_offset == 0.5:
        if not is_staggered(dim):
            integral_offset += 1
        return int(integral_offset), flip_staggered(dim)
    else:
        assert staggered_offset == 0
        return int(integral_offset), dim


def dimension_order_key(tag: Tag, kind: DimensionKind) -> tuple[int, str, str]:
    """
    Return the sort key of the dimension with `tag` and `kind` in `order_dimensions`.

    It needs no dimension, e.g. for names in generated code that only spell the tag.
    """
    # NOTE: the qualname first, not the tag: moving a declaration to another module must not
    # reorder a field's dimensions. The tag only breaks ties between same-named dimensions.
    return (_DIM_KIND_ORDER[kind], tag.rpartition(":")[2], tag)


def _dimension_order_key(dim: DimensionSpec) -> tuple[int, str, str]:
    # An edge dimension is ordered as its point dimension.
    return dimension_order_key(as_non_staggered(dim).tag, dim.kind)


def order_dimensions(dims: Iterable[DimensionSpec]) -> list[DimensionSpec]:
    """Find the canonical ordering of the dimensions in `dims`."""
    if sum(1 for dim in dims if dim.kind == DimensionKind.LOCAL) > 1:
        raise ValueError("There are more than one dimension with DimensionKind 'LOCAL'.")
    return sorted(dims, key=_dimension_order_key)


def check_dims(dims: Sequence[DimensionSpec]) -> None:
    _check_dims(tuple(dims))


@functools.cache
def _check_dims(dims: tuple[DimensionSpec, ...]) -> None:
    # A dimension and its staggered counterpart (i.e. sharing the same non-staggered base dimension)
    # denote different grid locations and must not appear together in the same field/domain: mixing
    # them is ambiguous (it makes `order_dimensions` non-total and produces duplicate backend tags).
    seen: dict[DimensionSpec, DimensionSpec] = {}
    for dim in dims:
        base = as_non_staggered(dim)
        if base in seen:
            raise ValueError(
                f"Dimensions '{seen[base]}' and '{dim}' cannot be combined: a dimension and its "
                f"staggered counterpart must not appear together in the same field or domain."
            )
        seen[base] = dim
    if list(dims) != order_dimensions(dims):
        raise ValueError(
            f"Dimensions '{', '.join(map(str, dims))}' are not ordered correctly, expected '{', '.join(map(str, order_dimensions(dims)))}'."
        )


def check_consistent_dimensions(dims: Iterable[DimensionSpec]) -> None:
    """
    Reject two different dimensions spelled with the same tag.

    They would collide on every identifier derived from the tag (gtfn tag types, DaCe symbols,
    offset-provider keys). The base of a staggered dimension is checked as well.
    """
    seen: dict[Tag, DimensionSpec] = {}
    for dim in (d for top in dims for d in (top, as_non_staggered(top))):
        if (other := seen.setdefault(dim.tag, dim)) != dim:
            raise ValueError(
                f"Two different dimensions share the tag '{dim.tag}': {_describe(other)} and"
                f" {_describe(dim)}. Was a dimension redefined (e.g. a notebook cell re-run with"
                " another 'kind'), or do the declarations of a dual pair not match?"
            )


def _describe(dim: DimensionSpec) -> str:
    axis = ", Cartesian axis" if dim.is_cartesian_axis else ""
    dual = f", {dim.cartesian_role} of the dual pair with '{dim.dual}'" if dim.dual else ""
    return f"'{dim.value}' ({dim.kind}{axis}{dual})"


def promote_dims(*dims_list: Sequence[DimensionSpec]) -> list[DimensionSpec]:
    """
    Find an ordering of multiple lists of dimensions.

    The resulting list contains all unique dimensions from the input lists,
    sorted first by dims_kind_order, i.e., `DimensionSpec.kind` (`HORIZONTAL` < `LOCAL` < `VERTICAL`) and then
    lexicographically by `DimensionSpec.value`.

    Examples:
        >>> from gt4py.next.common import DimensionSpec
        >>> I = DimensionSpec("I", DimensionKind.HORIZONTAL)
        >>> J = DimensionSpec("J", DimensionKind.HORIZONTAL)
        >>> K = DimensionSpec("K", DimensionKind.VERTICAL)
        >>> E2V = DimensionSpec("E2V", kind=DimensionKind.LOCAL)
        >>> E2C = DimensionSpec("E2C", kind=DimensionKind.LOCAL)
        >>> promote_dims([J, K], [I, K]) == [I, J, K]
        True
        >>> promote_dims([K, J], [I, K])
        Traceback (most recent call last):
        ...
        ValueError: Dimensions 'K[vertical], J[horizontal]' are not ordered correctly, expected 'J[horizontal], K[vertical]'.
        >>> promote_dims([I, K], [J, E2V]) == [I, J, E2V, K]
        True
        >>> promote_dims([I, E2C], [E2V, K])
        Traceback (most recent call last):
        ...
        ValueError: There are more than one dimension with DimensionKind 'LOCAL'.
    """
    return list(_promote_dims(tuple(tuple(dims) for dims in dims_list)))


@functools.cache
def _promote_dims(dims_list: tuple[tuple[DimensionSpec, ...], ...]) -> tuple[DimensionSpec, ...]:
    for dims in dims_list:
        check_dims(dims)
    unique_dims = {dim for dims in dims_list for dim in dims}

    promoted_dims = order_dimensions(unique_dims)
    check_dims(promoted_dims)
    return tuple(promoted_dims)


class _IndexSelectionBase(Generic[DimT_co]):
    """
    A point or a range on one dimension, in absolute coordinates: see `Index` and `IndexRange`.

    It holds the spec of the dimension, which GT4Py reads; `dim` gives the dimension as a class,
    and unpacking (`dim, value = I(3)`) gives the class and the value. It equals the pair
    `(dimension class, value)`, as a tuple.
    """

    __slots__ = ("dim_spec", "value")

    dim_spec: DimensionSpec
    value: Any

    def __init__(self, dim: DimensionLike, value: Any) -> None:
        object.__setattr__(self, "dim_spec", as_dimension_spec(dim))
        object.__setattr__(self, "value", value)

    @property
    def dim(self) -> type[DimT_co]:
        """The dimension, as a class (see `as_dimension_class`)."""
        return cast(type[DimT_co], as_dimension_class(self.dim_spec))

    def __iter__(self) -> Iterator[Any]:
        yield self.dim
        yield self.value

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f"'{type(self).__name__}' is immutable, cannot set '{name}'.")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"'{type(self).__name__}' is immutable, cannot delete '{name}'.")

    def __eq__(self, other: object) -> bool:
        if type(other) is type(self):
            assert isinstance(other, _IndexSelectionBase)
            return self.dim_spec == other.dim_spec and bool(self.value == other.value)
        if isinstance(other, tuple) and len(other) == 2:
            # a pair `(dimension class, value)`; a class never equals a spec
            dim, other_value = other
            return (
                isinstance(dim, DimensionMeta)
                and dim._gt_dimension_spec_ == self.dim_spec
                and bool(self.value == other_value)
            )
        return NotImplemented

    def __hash__(self) -> int:
        # the hash of the pair it equals: a dimension class hashes as its spec
        return hash((self.dim_spec, self.value))

    def __repr__(self) -> str:
        return f"{self.dim_spec.value}={self.value}"

    def __reduce__(self) -> tuple[type, tuple[Any, ...]]:
        return (type(self), (self.dim_spec, self.value))


class Index(_IndexSelectionBase[DimT_co]):
    """
    A point on one dimension, in absolute coordinates: `I(3)` (see `_IndexSelectionBase`).

    `value` is an `int`. Creating an index is a hot path, so `I(3)` keeps what it is given,
    without checking or converting it, and the type of `I(...)` is `int`. A range, `I[3]` or
    `I[3:5]`, converts NumPy integers to `int`.
    """

    __slots__ = ()

    value: int

    @overload
    def __init__(self: Index[DimT], dim: type[DimT], value: int) -> None: ...
    @overload
    def __init__(self: Index[Any], dim: DimensionSpec, value: int) -> None: ...
    def __init__(self, dim: DimensionLike, value: int) -> None:
        super().__init__(dim, value)


class IndexRange(_IndexSelectionBase[DimT_co]):
    """
    A range on one dimension, in absolute coordinates: `I[0:10]` (see `_IndexSelectionBase`).

    The range counterpart of an `Index`, which is a point on its dimension: both are an
    `IndexSelection`.
    """

    __slots__ = ()

    value: ranges.UnitRange

    @overload
    def __init__(self: IndexRange[DimT], dim: type[DimT], value: ranges.UnitRange) -> None: ...
    @overload
    def __init__(self: IndexRange[Any], dim: DimensionSpec, value: ranges.UnitRange) -> None: ...
    def __init__(self, dim: DimensionLike, value: ranges.UnitRange) -> None:
        super().__init__(dim, value)


#: A point or a range on one dimension, in absolute coordinates. Both hold the dimension in
#: `dim` and the selection in `value`, but they index differently: a point removes the
#: dimension from a field, while a range keeps it.
type IndexSelection[D: Dimension] = Index[D] | IndexRange[D]


IntIndex: TypeAlias = int | core_defs.IntegralScalar
RelativeIndexElement: TypeAlias = IntIndex | slice | types.EllipsisType

#: Slice syntax for a range on a dimension, `field[I(5):I(10)]`; a missing bound is open, and
#: the only step is 1. Evaluated lazily, because `slice` is not subscriptable at runtime.
type IndexSlice[D: Dimension] = (
    slice[Index[D], Index[D], Literal[1] | None]
    | slice[Index[D], None, Literal[1] | None]
    | slice[None, Index[D], Literal[1] | None]
)

AbsoluteIndexElement: TypeAlias = IndexSelection | IndexSlice
AnyIndexElement: TypeAlias = RelativeIndexElement | AbsoluteIndexElement
AbsoluteIndexSequence: TypeAlias = Sequence[IndexSelection | IndexSlice]
#: An absolute index after `embedded.common.canonicalize_any_index_sequence`: no slices.
CanonicalAbsoluteIndexSequence: TypeAlias = Sequence[IndexSelection]
RelativeIndexSequence: TypeAlias = tuple[
    slice | IntIndex | types.EllipsisType, ...
]  # is a tuple but called Sequence for symmetry
AnyIndexSequence: TypeAlias = RelativeIndexSequence | AbsoluteIndexSequence
AnyIndexSpec: TypeAlias = AnyIndexElement | AnyIndexSequence


def is_int_index(p: Any) -> TypeGuard[IntIndex]:
    # should be replaced by isinstance(p, IntIndex), but mypy complains with
    # `Argument 2 to "isinstance" has incompatible type "<typing special form>"; expected "_ClassInfo"  [arg-type]`
    return isinstance(p, (int, core_defs.INTEGRAL_TYPES))


def _is_strict_int_index(value: Any) -> TypeGuard[IntIndex]:
    # `bool` is an `int`, but `I[True]` is a mistake; a plain `int` first, as the common case
    return type(value) is int or (is_int_index(value) and not isinstance(value, bool))


def is_index_slice(obj: object) -> TypeGuard[IndexSlice[Any]]:
    """
    Check whether `obj` is an `IndexSlice`.

    That is a slice whose bounds are indices (or `None` for an open bound, but not
    both) and whose step is `None` or 1.
    """
    if not isinstance(obj, slice) or obj.step not in (None, 1):
        return False
    bounds = (obj.start, obj.stop)
    return any(isinstance(b, Index) for b in bounds) and all(
        b is None or isinstance(b, Index) for b in bounds
    )


def is_any_index_element(v: AnyIndexSpec) -> TypeGuard[AnyIndexElement]:
    return is_int_index(v) or isinstance(v, (IndexRange, Index, slice)) or v is Ellipsis


def is_absolute_index_sequence(
    v: AnyIndexSequence,
) -> TypeGuard[CanonicalAbsoluteIndexSequence]:
    return isinstance(v, Sequence) and all(isinstance(e, (IndexRange, Index)) for e in v)


def is_relative_index_sequence(v: AnyIndexSequence) -> TypeGuard[RelativeIndexSequence]:
    return isinstance(v, tuple) and all(
        isinstance(e, slice) or is_int_index(e) or e is Ellipsis for e in v
    )


def as_any_index_sequence(index: AnyIndexSpec) -> AnyIndexSequence:
    # `cast` because mypy/typing doesn't special case 1-element tuples, i.e. `tuple[A|B] != tuple[A]|tuple[B]`
    return cast(AnyIndexSequence, (index,) if is_any_index_element(index) else index)


def index_range(v: tuple[DimensionLike, ranges.RangeLike] | IndexRange[Any]) -> IndexRange[Any]:
    if isinstance(v, IndexRange):
        return v
    dim, rng = v
    return IndexRange(as_dimension_spec(dim), ranges.unit_range(rng))
