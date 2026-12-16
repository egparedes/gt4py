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
import types
from collections.abc import Iterable, Sequence
from typing import (
    TYPE_CHECKING,
    Any,
    Final,
    Generic,
    NamedTuple,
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
        The identity string of the dimension: `module:value`, or `value` for a spec without module.

        It names the dimension in the IR and, mangled by `gt4py.next.otf.codegen_utils.codegen_name`,
        in generated code.

        Examples:
            >>> DimensionSpec("IDim", module="pkg.grid").tag
            'pkg.grid:IDim'
            >>> DimensionSpec("IDim").tag
            'IDim'
        """
        return f"{self.module}:{self.value}" if self.module else self.value

    def __call__(self, val: int) -> Index:
        return Index(self, val)

    def __add__(self, offset: int | float) -> connectivities.Connectivity:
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
            return self._fields() == value._fields()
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
            return self._fields() != value._fields()
        if isinstance(value, core_defs.INTEGRAL_TYPES):
            raise NotImplementedError(
                "'Dimension.__ne__' with an integer value produces two disjoint domains, "
                "which is not supported. Use 'concat_where(dim < value, ...) "
                "concat_where(dim > value, ...)' to express the condition, see ADR 22."
            )
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._fields())


# The fields of `DimensionSpec` that its `repr` shows only when they differ from their default.
_OPTIONAL_SPEC_FIELDS: Final = {
    "module": "",
    "is_cartesian_axis": False,
    "cartesian_role": None,
    "dual": None,
}


Dimension: TypeAlias = DimensionSpec


if TYPE_CHECKING:
    # These exist as on-the fly replacements for Dimension instances
    # (which are not types) during typechecking (with mypy). We can
    # track up to four distinct dimensions at a time, everything beyond
    # becomes AnyDim

    @dataclasses.dataclass(frozen=True)
    class _DimA(Dimension): ...

    @dataclasses.dataclass(frozen=True)
    class _DimB(Dimension): ...

    @dataclasses.dataclass(frozen=True)
    class _DimC(Dimension): ...

    @dataclasses.dataclass(frozen=True)
    class _DimD(Dimension): ...

    @dataclasses.dataclass(frozen=True)
    class _AnyDim(Dimension): ...


def is_staggered(dim: DimensionSpec) -> bool:
    """Return whether `dim` is the edge dimension of a dual pair, i.e. a staggered dimension."""
    return dim.cartesian_role is CartesianRole.EDGE


def _not_staggerable_error(dim: DimensionSpec) -> TypeError:
    return TypeError(
        f"'{dim.value}' is not a declared Cartesian axis and cannot be staggered:"
        " only a dimension declared as 'CartesianDimension' has a staggered partner."
    )


def flip_staggered(dim: DimensionSpec) -> DimensionSpec:
    """
    Return the dual of `dim`: the other dimension of its dual pair.

    Raises:
        TypeError: If `dim` does not belong to a dual pair.
    """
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


def as_non_staggered(dim: DimensionSpec) -> DimensionSpec:
    """Return the point dimension of the dual pair of `dim` (`dim` itself if not an edge dimension)."""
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


class IndexRange(NamedTuple, Generic[ranges._Rng]):
    dim: DimensionSpec
    value: ranges._Rng

    def __str__(self) -> str:
        return f"{self.dim}={self.value}"


IntIndex: TypeAlias = int | core_defs.IntegralScalar


class Index(NamedTuple):
    dim: DimensionSpec
    value: IntIndex

    def __str__(self) -> str:
        return f"{self.dim}={self.value}"


FiniteIndexRange: TypeAlias = IndexRange[ranges.FiniteUnitRange]
RelativeIndexElement: TypeAlias = IntIndex | slice | types.EllipsisType
IndexSlice: TypeAlias = slice  # once slice is generic we should do: slice[Index | None, Index | None, Literal[1] | None], see https://peps.python.org/pep-0696/
AbsoluteIndexElement: TypeAlias = Index | IndexRange | IndexSlice
AnyIndexElement: TypeAlias = RelativeIndexElement | AbsoluteIndexElement
AbsoluteIndexSequence: TypeAlias = Sequence[IndexRange | Index]
RelativeIndexSequence: TypeAlias = tuple[
    slice | IntIndex | types.EllipsisType, ...
]  # is a tuple but called Sequence for symmetry
AnyIndexSequence: TypeAlias = RelativeIndexSequence | AbsoluteIndexSequence
AnyIndexSpec: TypeAlias = AnyIndexElement | AnyIndexSequence


def is_int_index(p: Any) -> TypeGuard[IntIndex]:
    # should be replaced by isinstance(p, IntIndex), but mypy complains with
    # `Argument 2 to "isinstance" has incompatible type "<typing special form>"; expected "_ClassInfo"  [arg-type]`
    return isinstance(p, (int, core_defs.INTEGRAL_TYPES))


def is_finite_index_range(v: IndexRange) -> TypeGuard[FiniteIndexRange]:
    return ranges.UnitRange.is_finite(v.value)


def is_index_slice(obj: object) -> TypeGuard[IndexSlice]:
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


def is_absolute_index_sequence(v: AnyIndexSequence) -> TypeGuard[AbsoluteIndexSequence]:
    return isinstance(v, Sequence) and all(isinstance(e, (IndexRange, Index)) for e in v)


def is_relative_index_sequence(v: AnyIndexSequence) -> TypeGuard[RelativeIndexSequence]:
    return isinstance(v, tuple) and all(
        isinstance(e, slice) or is_int_index(e) or e is Ellipsis for e in v
    )


def as_any_index_sequence(index: AnyIndexSpec) -> AnyIndexSequence:
    # `cast` because mypy/typing doesn't special case 1-element tuples, i.e. `tuple[A|B] != tuple[A]|tuple[B]`
    return cast(AnyIndexSequence, (index,) if is_any_index_element(index) else index)


def index_range(v: tuple[DimensionSpec, ranges.RangeLike]) -> IndexRange:
    if isinstance(v, IndexRange):
        return v
    return IndexRange(v[0], ranges.unit_range(v[1]))
