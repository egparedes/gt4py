# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import copy
import dataclasses
import os
import pickle
import re
import subprocess
import sys
import types
from typing import Optional, Pattern

import numpy as np
import pytest

import gt4py.next.common as common
from gt4py.next import fingerprinting
from gt4py.next.common import (
    CartesianAxisEdge,
    CartesianAxisPoint,
    CartesianDimension,
    Dimension,
    DimensionKind,
    DimensionSpec,
    Domain,
    Index,
    IndexRange,
    Infinity,
    UnitRange,
    index_range,
    promote_dims,
)

from next_tests.unit_tests.common_tests.dims import CARTESIAN_SHIFT_CASES


# The dimensions are declared here, not imported from `dims`, because the tests below check the
# module a dimension is declared in (its tag).
class IHalfDim(CartesianAxisEdge["IDim"]): ...


class IDim(CartesianAxisPoint[IHalfDim]): ...


class JDim(CartesianDimension): ...


class KDim(CartesianDimension, kind=DimensionKind.VERTICAL): ...


class ECDim(Dimension): ...


class V2E(Dimension, kind=DimensionKind.LOCAL): ...


class E2C2V(Dimension, kind=DimensionKind.LOCAL): ...


class Outer:
    class Inner(Dimension): ...


_DECLARATION_BASES = [
    Dimension,
    CartesianDimension,
    common.HasDual,
    CartesianAxisPoint,
    CartesianAxisEdge,
]


def _declare(source: str, name: str, module: str = __name__, **names: object) -> type:
    """Run `source`, a declaration of the class `name` in `module`, and return that class."""
    namespace = {
        **names,
        "__name__": module,
        "CartesianAxisEdge": CartesianAxisEdge,
        "CartesianAxisPoint": CartesianAxisPoint,
        "CartesianDimension": CartesianDimension,
        "Dimension": Dimension,
        "DimensionKind": DimensionKind,
        "DualOf": common.DualOf,
    }
    exec(source, namespace)
    return namespace[name]


def _redeclare(
    source: str = "class Redeclared(CartesianDimension): ...", **names: object
) -> type[Dimension]:
    """Run the declaration of `Redeclared`, as a re-run notebook cell would."""
    return _declare(source, "Redeclared", **names)


@pytest.mark.parametrize(
    "index_range_like", [(IDim, (2, 4)), (IDim, range(2, 4)), (IDim, UnitRange(2, 4))]
)
def test_index_range_like(index_range_like):
    assert index_range(index_range_like) == IDim[2:4]


@pytest.mark.parametrize(
    "selection, expected",
    [
        (IDim(3), "IDim=3"),
        (IDim[3], "IDim=(3:4)"),
        (IDim[0:9], "IDim=(0:9)"),
        (IDim[:3], "IDim=(-inf:3)"),
        (IDim[3:], "IDim=(3:inf)"),
    ],
)
def test_index_selection_str(selection, expected):
    # a point and a range print alike, by the dimension's short name
    assert str(selection) == repr(selection) == expected


class TestIndex:
    """`I(3)`: a point on a dimension, which is not an instance of the dimension class."""

    def test_calling_a_dimension_makes_an_index(self):
        index = IDim(3)
        assert type(index) is Index and index.value == 3
        assert common.as_dimension_spec(index.dim) == IDim.spec
        assert not isinstance(index, IDim)

    def test_compares_and_hashes_by_dimension_and_value(self):
        assert IDim(3) == IDim(3) and hash(IDim(3)) == hash(IDim(3))
        assert IDim(3) != IDim(4) and IDim(3) != JDim(3) and IDim(3) != IHalfDim(3)
        assert len({IDim(3), IDim(3), JDim(3)}) == 2

    def test_is_immutable(self):
        with pytest.raises(AttributeError):
            IDim(3).value = 4  # type: ignore[misc] # on purpose

    def test_pickles(self):
        for index in (IDim(3), IHalfDim(-1)):
            assert pickle.loads(pickle.dumps(index)) == index

    def test_copies_are_equal(self):
        for selection in (IDim(3), IDim[0:3]):
            assert copy.copy(selection) == selection == copy.deepcopy(selection)

    def test_a_dimension_has_no_value(self):
        with pytest.raises(AttributeError):
            IDim.value  # type: ignore[attr-defined] # on purpose


class TestIndexRange:
    """`I[3]` and `I[3:5]`: a range on a dimension."""

    @pytest.mark.parametrize(
        "key, expected",
        [
            (3, UnitRange(3, 4)),
            (-3, UnitRange(-3, -2)),
            (np.int32(5), UnitRange(5, 6)),
            (slice(0, 10), UnitRange(0, 10)),
            (slice(-5, -2), UnitRange(-5, -2)),
            (slice(None, 10), UnitRange(Infinity.NEGATIVE, 10)),
            (slice(0, None), UnitRange(0, Infinity.POSITIVE)),
            (slice(None, None), UnitRange.infinite()),
            (slice(np.int64(1), 4), UnitRange(1, 4)),
        ],
    )
    def test_subscription(self, key, expected):
        selection = IDim[key]
        assert type(selection) is IndexRange and selection.value == expected
        assert selection == IDim.spec[key]

    @pytest.mark.parametrize("dtype", [np.int8, np.int32, np.int64, np.uint32])
    def test_a_numpy_integer_does_not_overflow(self, dtype):
        top = int(np.iinfo(dtype).max)
        assert IDim[dtype(top)].value == UnitRange(top, top + 1)
        assert IDim[dtype(1) : dtype(top)].value == UnitRange(1, top)
        assert type(IDim[dtype(top)].value.stop) is int

    @pytest.mark.parametrize(
        "key",
        [
            slice(0, 10, 1),
            slice(0, 10, 2),
            True,
            slice(True, 3),
            1.0,
            slice(0.0, 1),
            "0",
            slice("0", None),
            None,
            (0, 1),
            JDim,
        ],
    )
    def test_invalid_keys(self, key):
        with pytest.raises(TypeError, match=r"'IDim\[...\]' takes"):
            IDim[key]

    @pytest.mark.parametrize("base", [Dimension, CartesianDimension])
    def test_declaration_bases_have_no_ranges(self, base):
        with pytest.raises(TypeError, match="not a dimension"):
            base[0:3]

    def test_compares_hashes_and_pickles(self):
        assert IDim[0:3] == IDim[0:3] and hash(IDim[0:3]) == hash(IDim[0:3])
        assert IDim[0:3] != JDim[0:3] and IDim[0:3] != IDim[0:4]
        assert pickle.loads(pickle.dumps(IDim[0:3])) == IDim[0:3]

    def test_a_dimension_is_not_iterable(self):
        # `__getitem__` takes integers, which must not make the class a sequence
        with pytest.raises(TypeError, match="not iterable"):
            list(IDim)
        with pytest.raises(TypeError, match="not iterable"):
            3 in IDim  # type: ignore[operator] # on purpose
        with pytest.raises(TypeError, match="not iterable"):
            list(IDim.spec)


@pytest.mark.parametrize(
    "obj, expected",
    [
        (slice(IDim(1), IDim(3)), True),
        (slice(IDim(1), IDim(3), 1), True),
        (slice(IDim(1), None), True),
        (slice(None, IDim(3)), True),
        (slice(None, None), False),
        (slice(0, 10), False),
        (slice(IDim(1), 7), False),
        (slice(IDim(1), IDim(3), 2), False),
        (IDim(1), False),
    ],
)
def test_is_index_slice(obj, expected):
    assert common.is_index_slice(obj) is expected


def dimension_promotion_cases() -> list[
    tuple[list[list[DimensionSpec]], list[DimensionSpec] | None, None | Pattern]
]:
    I, J, K, v2e, e2c2v = IDim.spec, JDim.spec, KDim.spec, V2E.spec, E2C2V.spec
    return [
        # list of list of dimensions, expected result, expected error message
        ([[I, J], [I]], [I, J], None),
        ([[J], [I, J]], [I, J], None),
        ([[J, K], [I, J]], [I, J, K], None),
        (
            [[I, J], [J, I]],
            None,
            "Dimensions 'JDim[horizontal], IDim[horizontal]' are not ordered correctly, expected 'IDim[horizontal], JDim[horizontal]'.",
        ),
        ([[J, K], [I, K]], [I, J, K], None),
        (
            [[K, J], [I, K]],
            None,
            "Dimensions 'KDim[vertical], JDim[horizontal]' are not ordered correctly, expected 'JDim[horizontal], KDim[vertical]'.",
        ),
        (
            [[J, v2e], [I, e2c2v, K]],
            None,
            "There are more than one dimension with DimensionKind 'LOCAL'.",
        ),
        ([[J, v2e], [I, K]], [I, J, v2e, K], None),
        # a dimension and its staggered counterpart must not be promoted into the same field
        ([[I], [IHalfDim.spec]], None, "staggered counterpart must not appear together"),
    ]


@pytest.mark.parametrize("dim_list,expected_result,expected_error_msg", dimension_promotion_cases())
def test_dimension_promotion(
    dim_list: list[list[DimensionSpec]],
    expected_result: Optional[list[DimensionSpec]],
    expected_error_msg: Optional[str],
):
    if expected_result:
        assert promote_dims(*dim_list) == expected_result
    else:
        with pytest.raises(Exception) as exc_info:
            promote_dims(*dim_list)

        assert exc_info.match(re.escape(expected_error_msg))


def test_dimension_promotion_repeated_calls():
    I, K = DimensionSpec("I"), DimensionSpec("K", kind=DimensionKind.VERTICAL)

    first = promote_dims([I], [K])
    first.append(DimensionSpec("J"))

    assert promote_dims([I], [K]) == [I, K]
    for _ in range(2):
        with pytest.raises(ValueError, match="not ordered correctly"):
            promote_dims([K, I])
        with pytest.raises(ValueError, match="not ordered correctly"):
            common.check_dims([K, I])


@pytest.mark.parametrize("dim, offset, exp_codomain, exp_offset", CARTESIAN_SHIFT_CASES)
def test_cartesian_shift(dim, offset, exp_codomain, exp_offset):
    shift_offset, codomain = common.cartesian_shift(dim.spec, offset)
    assert codomain == exp_codomain.spec
    assert shift_offset == exp_offset and type(shift_offset) is int


class TestDimensionComparisonOperators:
    """Test Dimension comparison operators return correct Domain objects."""

    def test_gt(self):
        result = IDim > 3
        assert result == Domain(dims=(IDim,), ranges=(UnitRange(4, Infinity.POSITIVE),))

    def test_ge(self):
        result = IDim >= 3
        assert result == Domain(dims=(IDim,), ranges=(UnitRange(3, Infinity.POSITIVE),))

    def test_lt(self):
        result = IDim < 3
        assert result == Domain(dims=(IDim,), ranges=(UnitRange(Infinity.NEGATIVE, 3),))

    def test_le(self):
        result = IDim <= 3
        assert result == Domain(dims=(IDim,), ranges=(UnitRange(Infinity.NEGATIVE, 4),))

    def test_eq_int(self):
        result = IDim == 3
        assert result == Domain(dims=(IDim,), ranges=(UnitRange(3, 4),))

    def test_ne_int(self):
        """Dimension.__ne__ with int raises NotImplementedError."""
        with pytest.raises(NotImplementedError):
            IDim != 3

    def test_reverse_gt(self):
        assert (5 > IDim) == (IDim < 5)

    def test_reverse_ge(self):
        assert (5 >= IDim) == (IDim <= 5)

    def test_reverse_lt(self):
        assert (5 < IDim) == (IDim > 5)

    def test_reverse_le(self):
        assert (5 <= IDim) == (IDim >= 5)

    def test_reverse_eq(self):
        assert (3 == IDim) == (IDim == 3)

    def test_reverse_ne(self):
        with pytest.raises(NotImplementedError):
            3 != IDim

    def test_the_spec_has_the_same_operators(self):
        assert (IDim.spec < 3) == (IDim < 3) and (IDim.spec == 3) == (IDim == 3)
        with pytest.raises(NotImplementedError):
            IDim.spec != 3


class TestDimensionDeclaration:
    def test_spec(self):
        assert IDim.spec == DimensionSpec(
            "IDim",
            module=__name__,
            is_cartesian_axis=True,
            cartesian_role=common.CartesianRole.POINT,
            dual="IHalfDim",
        )
        assert KDim.spec == DimensionSpec(
            "KDim", DimensionKind.VERTICAL, module=__name__, is_cartesian_axis=True
        )
        assert V2E.spec == DimensionSpec("V2E", DimensionKind.LOCAL, module=__name__)

    def test_tag_kind_and_names(self):
        assert IDim.tag == IDim.spec.tag == f"{__name__}:IDim"
        assert KDim.kind is DimensionKind.VERTICAL
        assert str(KDim) == "KDim[vertical]"
        assert repr(KDim) == f"{__name__}:KDim[vertical]"

    def test_a_nested_dimension_is_tagged_by_its_qualified_name(self):
        assert Outer.Inner.tag == f"{__name__}:Outer.Inner"
        assert str(Outer.Inner) == "Outer.Inner[horizontal]"
        assert Outer.Inner.__name__ == "Inner"

    def test_a_function_local_dimension(self):
        def make() -> type[Dimension]:
            class Local(Dimension, kind=DimensionKind.LOCAL): ...

            return Local

        local = make()
        assert local.tag == f"{__name__}:{make.__qualname__}.<locals>.Local"
        # declared again on the next call: the same dimension
        assert make() == local and make() is not local

    def test_the_tag_cannot_be_set_in_the_body(self):
        with pytest.raises(TypeError, match="sets 'tag' in its class body"):
            _redeclare("class Redeclared(Dimension):\n    tag = 'other:Name'")

    def test_the_kind_is_given_once(self):
        with pytest.raises(TypeError, match="gives its kind twice"):
            _redeclare(
                "class Redeclared(CartesianDimension, kind=DimensionKind.VERTICAL):\n"
                "    kind = DimensionKind.HORIZONTAL"
            )

    def test_the_metaclass_follows_the_base(self):
        assert type(IDim) is common.CartesianDimensionMeta
        assert type(KDim) is common.CartesianDimensionMeta
        assert type(ECDim) is common.DimensionMeta
        with pytest.raises(TypeError, match="has the metaclass of the dimensions on a Cartesian"):
            _redeclare(
                "class Redeclared(Dimension, metaclass=CartesianDimensionMeta): ...",
                CartesianDimensionMeta=common.CartesianDimensionMeta,
            )

    def test_copies_are_the_same_dimension(self):
        for dim in (IDim, IHalfDim, ECDim):
            assert copy.copy(dim) is dim and copy.deepcopy(dim) is dim

    def test_a_cartesian_axis_is_not_local(self):
        with pytest.raises(TypeError, match="cannot have kind 'local'"):
            _redeclare("class Redeclared(CartesianDimension, kind=DimensionKind.LOCAL): ...")

    @pytest.mark.parametrize(
        "body, match",
        [
            ("def helper(self): ...", "declares 'helper'"),
            ("size = 3", "declares 'size'"),
            ("x: int", "declares '__annotat"),
            ("__slots__ = ()", "declares '__slots__'"),
            ("kind = (lambda: __class__, DimensionKind.VERTICAL)[1]", "'__classcell__' comes"),
        ],
    )
    def test_body_must_be_empty(self, body, match):
        with pytest.raises(TypeError, match=match):
            _redeclare(f"class Redeclared(CartesianDimension):\n    {body}")

    def test_body_may_have_a_docstring_and_the_kind(self):
        dim = _redeclare(
            "class Redeclared(CartesianDimension):\n"
            "    'A documented dimension.'\n"
            "    kind = DimensionKind.VERTICAL\n"
        )
        assert dim.kind is DimensionKind.VERTICAL and dim.spec.kind is DimensionKind.VERTICAL
        assert dim.__doc__ == "A documented dimension."

    def test_kind_is_normalized(self):
        dim = _redeclare("class Redeclared(Dimension, kind='local'): ...")
        assert dim.kind is DimensionKind.LOCAL
        with pytest.raises(ValueError, match="not a valid DimensionKind"):
            _redeclare("class Redeclared(Dimension, kind='diagonal'): ...")

    @pytest.mark.parametrize("name", ["kind", "__module__", "__qualname__", "__name__", "other"])
    def test_a_dimension_is_frozen(self, name):
        dim = _redeclare("class Redeclared(Dimension, kind='vertical'): ...")
        spec = dim.spec
        with pytest.raises(AttributeError, match="cannot be changed after its declaration"):
            setattr(dim, name, "other")
        with pytest.raises(AttributeError, match="cannot be changed after its declaration"):
            delattr(dim, name)
        assert dim.spec == spec and dim.kind is DimensionKind.VERTICAL

    @pytest.mark.parametrize("base", _DECLARATION_BASES)
    def test_a_declaration_base_is_frozen(self, base):
        with pytest.raises(AttributeError, match="cannot be changed after its declaration"):
            base.kind = DimensionKind.VERTICAL

    @pytest.mark.parametrize(
        "bases",
        ["ECDim", "Mixin, Dimension", "common.HasDual['X']", "CartesianDimension, Mixin"],
    )
    def test_must_subclass_one_declaration_base(self, bases):
        with pytest.raises(TypeError, match=r"must subclass exactly one"):
            _redeclare(
                f"class Mixin: ...\nclass Redeclared({bases}): ...", ECDim=ECDim, common=common
            )

    @pytest.mark.parametrize("base", _DECLARATION_BASES)
    def test_declaration_bases_are_not_dimensions(self, base):
        with pytest.raises(TypeError, match="is a base class for declaring dimensions"):
            base.spec
        with pytest.raises(TypeError, match="is a base class for declaring dimensions"):
            common.as_dimension_spec(base)
        with pytest.raises(TypeError, match="is a base class for declaring dimensions"):
            base(3)

    @pytest.mark.parametrize("base", _DECLARATION_BASES)
    def test_declaration_bases_print_as_classes(self, base):
        assert str(base) == repr(base) == f"<class '{base.__module__}.{base.__qualname__}'>"

    @pytest.mark.parametrize("base", _DECLARATION_BASES)
    def test_declaration_bases_are_fingerprinted_in_annotations(self, base):
        # e.g. in an annotation of a fingerprinted function
        assert fingerprinting.strict_fingerprinter(base)
        assert fingerprinting.strict_fingerprinter(type[base])
        assert fingerprinting.strict_fingerprinter(list[type[base]])

    @pytest.mark.parametrize("base", _DECLARATION_BASES)
    def test_declaration_bases_pickle_by_reference(self, base):
        assert pickle.loads(pickle.dumps(base)) is base

    def test_a_spawn_worker_main_is_the_main_module(self):
        dim = _declare("class FromWorker(Dimension): ...", "FromWorker", module="__mp_main__")
        assert dim.__module__ == "__main__" and dim.tag == "__main__:FromWorker"

    def test_the_legacy_call_is_rejected(self):
        with pytest.raises(TypeError, match="is a base class for declaring dimensions"):
            Dimension("I")  # type: ignore[call-arg] # on purpose
        with pytest.raises(TypeError, match="is a base class for declaring dimensions"):
            Dimension("K", kind=DimensionKind.VERTICAL)  # type: ignore[call-arg] # on purpose


class TestDimensionEquality:
    def test_a_redeclaration_is_the_same_dimension(self):
        first, second = _redeclare(), _redeclare()
        assert first is not second
        assert first == second and not first != second and hash(first) == hash(second)
        assert {first: 1}[second] == 1

    def test_a_dimension_is_not_its_spec(self):
        assert IDim != IDim.spec and not IDim == IDim.spec
        assert IDim.spec != IDim and not IDim.spec == IDim
        assert hash(IDim) == hash(IDim.spec)

    def test_a_mesh_location_is_not_the_cartesian_axis_of_the_same_name(self):
        location = _redeclare("class Redeclared(Dimension): ...")
        axis = _redeclare()
        assert location.tag == axis.tag and location != axis

    def test_another_kind_is_another_dimension(self):
        assert _redeclare() != _redeclare(
            "class Redeclared(CartesianDimension, kind=DimensionKind.VERTICAL): ..."
        )

    def test_a_different_name_is_a_different_dimension(self):
        assert IDim != JDim and not IDim == JDim
        assert IDim != IHalfDim

    def test_declaration_bases_compare_by_identity(self):
        assert Dimension == Dimension and Dimension != CartesianDimension
        assert hash(Dimension) == type.__hash__(Dimension)


class TestDualPairs:
    def test_the_pair_names_each_other(self):
        assert IDim.dual is IHalfDim and IHalfDim.dual is IDim
        assert IDim.spec.cartesian_role is common.CartesianRole.POINT
        assert IHalfDim.spec.cartesian_role is common.CartesianRole.EDGE
        assert issubclass(IDim, common.HasDual) and issubclass(IDim, CartesianDimension)

    def test_flip_staggered_gives_the_spec_of_the_dual(self):
        assert common.flip_staggered(IDim.spec) == IHalfDim.spec
        assert common.flip_staggered(IHalfDim.spec) == IDim.spec
        assert common.is_staggered(IHalfDim.spec) and not common.is_staggered(IDim.spec)
        assert common.as_non_staggered(IHalfDim.spec) == IDim.spec

    def test_the_staggering_helpers_give_classes_for_classes(self):
        assert common.flip_staggered(IDim) is IHalfDim and common.flip_staggered(IHalfDim) is IDim
        assert common.is_staggered(IHalfDim) and not common.is_staggered(IDim)
        assert common.as_non_staggered(IHalfDim) is IDim and common.as_non_staggered(IDim) is IDim
        with pytest.raises(TypeError, match="not a Cartesian axis"):
            common.flip_staggered(ECDim)

    def test_a_vertical_pair(self):
        edge = _declare(
            "class KHalf(CartesianAxisEdge['K'], kind=DimensionKind.VERTICAL): ...\n"
            "class K(CartesianAxisPoint[KHalf], kind=DimensionKind.VERTICAL): ...",
            "KHalf",
        )
        assert edge.dual.dual is edge
        assert common.flip_staggered(edge.spec) == edge.dual.spec
        assert common.flip_staggered(edge.dual.spec) == edge.spec

    def test_a_dual_of_alias(self):
        point = _declare(
            "class P(CartesianAxisPoint[DualOf['E']]): ...\n"
            "class E(CartesianAxisEdge[DualOf[P]]): ...",
            "P",
        )
        assert point.dual.dual is point and point.spec.dual == "E"

    def test_a_dual_named_by_a_string_after_its_declaration_is_checked(self, monkeypatch):
        # the declared partner is looked up in its module, so the declarations run in a real one
        def declare_in_module(source: str) -> type:
            module = types.ModuleType("next_tests.unit_tests.common_tests._string_duals")
            monkeypatch.setitem(sys.modules, module.__name__, module)
            module.__dict__.update(CartesianAxisEdge=CartesianAxisEdge, DimensionKind=DimensionKind)
            module.__dict__.update(CartesianAxisPoint=CartesianAxisPoint)
            exec(source, module.__dict__)
            return module.P

        point = declare_in_module(
            "class P(CartesianAxisPoint['E']): ...\nclass E(CartesianAxisEdge['P']): ..."
        )
        assert point.dual.dual is point
        with pytest.raises(TypeError, match="must have the same kind"):
            declare_in_module(
                "class P(CartesianAxisPoint['E']): ...\n"
                "class E(CartesianAxisEdge['P'], kind=DimensionKind.VERTICAL): ..."
            )

    @pytest.mark.parametrize(
        "redeclaration",
        [
            # the kind changed
            "class KHalf(CartesianAxisEdge['K'], kind=DimensionKind.VERTICAL): ...\n"
            "class K(CartesianAxisPoint[KHalf], kind=DimensionKind.VERTICAL): ...",
            # the roles swapped
            "class K(CartesianAxisEdge['KHalf']): ...\nclass KHalf(CartesianAxisPoint[K]): ...",
        ],
        ids=["kind", "roles"],
    )
    def test_a_pair_redeclared_with_changes_is_linked_to_itself(self, monkeypatch, redeclaration):
        # a re-run notebook cell: the dual named by a string is first found as the stale one
        module = types.ModuleType("next_tests.unit_tests.common_tests._rerun_cell")
        monkeypatch.setitem(sys.modules, module.__name__, module)
        module.__dict__.update(
            CartesianAxisEdge=CartesianAxisEdge,
            CartesianAxisPoint=CartesianAxisPoint,
            DimensionKind=DimensionKind,
        )
        exec(
            "class KHalf(CartesianAxisEdge['K']): ...\nclass K(CartesianAxisPoint[KHalf]): ...",
            module.__dict__,
        )
        old_k, old_khalf = module.K, module.KHalf
        exec(redeclaration, module.__dict__)
        k, khalf = module.K, module.KHalf
        assert k.dual is khalf and khalf.dual is k
        assert k != old_k and khalf != old_khalf
        assert common.flip_staggered(k.spec) == khalf.spec
        assert common.flip_staggered(khalf.spec) == k.spec

    def test_a_redeclared_dimension_still_checks_a_genuine_dual(self, monkeypatch):
        # re-running only the declaration that names its dual by a string links it to that dual
        module = types.ModuleType("next_tests.unit_tests.common_tests._rerun_cell")
        monkeypatch.setitem(sys.modules, module.__name__, module)
        module.__dict__.update(CartesianAxisEdge=CartesianAxisEdge)
        module.__dict__.update(CartesianAxisPoint=CartesianAxisPoint)
        exec(
            "class KHalf(CartesianAxisEdge['K']): ...\nclass K(CartesianAxisPoint[KHalf]): ...",
            module.__dict__,
        )
        k = module.K
        exec("class KHalf(CartesianAxisEdge['K']): ...", module.__dict__)
        assert module.KHalf.dual is k and k.dual is module.KHalf

    def test_a_function_local_pair(self):
        def make() -> type[Dimension]:
            class KHalf(CartesianAxisEdge["K"], kind=DimensionKind.VERTICAL): ...

            class K(CartesianAxisPoint[KHalf], kind=DimensionKind.VERTICAL): ...

            return K

        k = make()
        assert k.dual.dual is k and k.spec.dual == f"{make.__qualname__}.<locals>.KHalf"
        assert common.flip_staggered(k.spec) == k.dual.spec
        # declared again: a new pair, equal to the first one and linked to itself
        k_again = make()
        assert k_again == k and k_again.dual == k.dual
        assert k_again.dual is not k.dual and k_again.dual.dual is k_again and k.dual.dual is k

    def test_the_dual_must_be_in_the_same_module(self):
        edge = _declare("class E(CartesianAxisEdge['P']): ...", "E", module="other.module")
        with pytest.raises(TypeError, match="must be declared in the same module"):
            _declare("class P(CartesianAxisPoint[E]): ...", "P", E=edge)

    def test_the_dual_must_have_the_same_kind(self):
        with pytest.raises(TypeError, match="must have the same kind"):
            _declare(
                "class E(CartesianAxisEdge['P'], kind=DimensionKind.VERTICAL): ...\n"
                "class P(CartesianAxisPoint[E]): ...",
                "P",
            )

    def test_the_dual_must_name_this_dimension(self):
        with pytest.raises(TypeError, match="is declared as the dual of 'Q', not of 'P'"):
            _declare(
                "class E(CartesianAxisEdge['Q']): ...\nclass P(CartesianAxisPoint[E]): ...", "P"
            )

    @pytest.mark.parametrize(
        "source, match",
        [
            (
                "class E(CartesianAxisPoint['P']): ...\nclass P(CartesianAxisPoint[E]): ...",
                "its dual must be a 'CartesianAxisEdge'",
            ),
            (
                "class E(CartesianDimension): ...\nclass P(CartesianAxisPoint[E]): ...",
                "its dual must be a 'CartesianAxisEdge'",
            ),
            ("class P(CartesianAxisPoint): ...", "must name its dual"),
            ("class P(CartesianAxisPoint[CartesianAxisEdge]): ...", "must name its dual"),
        ],
    )
    def test_the_dual_must_be_the_other_role(self, source, match):
        with pytest.raises(TypeError, match=match):
            _declare(source, "P")

    def test_an_undeclared_dual(self):
        edge = _declare("class E(CartesianAxisEdge['Undeclared']): ...", "E")
        with pytest.raises(TypeError, match="'Undeclared' of dimension 'E' has not been declared"):
            edge.dual

    def test_a_redeclared_pair(self):
        source = "class E(CartesianAxisEdge['P']): ...\nclass P(CartesianAxisPoint[E]): ..."
        first, second = _declare(source, "P"), _declare(source, "P")
        assert first == second and second.dual.dual is second

    def test_only_a_pair_has_half_shifts(self):
        with pytest.raises(TypeError, match="without a declared dual and cannot be staggered"):
            JDim + 0.5
        with pytest.raises(TypeError, match="without a declared dual and cannot be staggered"):
            common.flip_staggered(JDim.spec)
        with pytest.raises(TypeError, match="is not a Cartesian axis and cannot be staggered"):
            common.flip_staggered(ECDim.spec)


class TestConversions:
    def test_as_dimension_spec(self):
        assert common.as_dimension_spec(IDim) == IDim.spec
        assert common.as_dimension_spec(IDim.spec) is IDim.spec
        with pytest.raises(TypeError, match="Expected a dimension"):
            common.as_dimension_spec("IDim")  # type: ignore[arg-type] # on purpose

    @pytest.mark.parametrize("dim", [IDim, IHalfDim, KDim, ECDim, V2E, Outer.Inner])
    def test_a_declared_class_is_found(self, dim):
        assert common.as_dimension_class(dim.spec) is dim

    def test_a_function_local_class_is_made_again(self):
        def make() -> type[Dimension]:
            class Local(Dimension): ...

            return Local

        local = make()
        made = common.as_dimension_class(local.spec)
        assert made == local and made.spec == local.spec and made.__name__ == "Local"

    def test_a_class_with_another_spec_is_not_found(self):
        spec = DimensionSpec("IDim", DimensionKind.VERTICAL, module=__name__)
        made = common.as_dimension_class(spec)
        assert made is not IDim and made.spec == spec

    def test_the_module_is_not_imported(self):
        module = "next_tests.unit_tests.common_tests._never_imported"
        assert module not in sys.modules
        made = common.as_dimension_class(DimensionSpec("Cell", module=module))
        assert module not in sys.modules
        assert made.tag == f"{module}:Cell" and issubclass(made, Dimension)
        assert not issubclass(made, CartesianDimension)

    def test_a_pair_is_made_with_its_dual(self):
        spec = DimensionSpec(
            "P",
            module="next_tests.nowhere",
            is_cartesian_axis=True,
            cartesian_role=common.CartesianRole.POINT,
            dual="E",
        )
        made = common.as_dimension_class(spec)
        assert issubclass(made, CartesianAxisPoint) and made.spec == spec
        assert made.dual.dual is made and made.dual.spec == common.flip_staggered(spec)

    def test_a_dual_of_a_declared_dimension_is_found(self):
        made = common.as_dimension_class(
            DimensionSpec(
                "IDim",
                kind=DimensionKind.VERTICAL,
                module=__name__,
                is_cartesian_axis=True,
                cartesian_role=common.CartesianRole.POINT,
                dual="IHalfDim",
            )
        )
        # another kind: not the declared pair
        assert made.dual is not IHalfDim and made.dual.dual is made


class TestCartesianDimension:
    def test_axis_levels(self):
        assert issubclass(IDim, CartesianAxisPoint) and issubclass(IHalfDim, CartesianAxisEdge)
        assert issubclass(CartesianAxisPoint, common.HasDual)
        assert issubclass(common.HasDual, CartesianDimension)
        assert issubclass(CartesianDimension, Dimension)
        assert not issubclass(ECDim, CartesianDimension)

    @pytest.mark.parametrize("dim", [IDim, IHalfDim, JDim])
    def test_shift_along_an_axis(self, dim):
        for conn in (dim + 1, dim - 1):
            assert common.as_dimension_spec(conn.codomain) == dim.spec

    @pytest.mark.parametrize("dim", [IDim, IHalfDim])
    def test_half_shift_to_the_dual(self, dim):
        assert common.as_dimension_spec((dim + 0.5).codomain) == dim.dual.spec

    @pytest.mark.parametrize("dim", [ECDim, V2E])
    @pytest.mark.parametrize("op", [lambda d: d + 1, lambda d: d - 1, lambda d: d + 0.5])
    def test_no_index_arithmetic_off_an_axis(self, dim, op):
        with pytest.raises(TypeError, match="is not a Cartesian axis"):
            op(dim)
        with pytest.raises(TypeError, match="is not a Cartesian axis"):
            op(dim.spec)

    def test_comparisons_stay_on_every_dimension(self):
        # `concat_where(EdgeDim < n, ...)` over a mesh location must keep working
        assert (ECDim < 5) == Domain(
            dims=(ECDim,), ranges=(UnitRange(common.Infinity.NEGATIVE, 5),)
        )
        assert (ECDim == 3) == Domain(dims=(ECDim,), ranges=(UnitRange(3, 4),))


def test_a_dimension_fingerprint_is_its_spec():
    # `kind` sets the layout order and the dual allows half shifts, so a dimension redefined
    # under the same name with another one (a re-run notebook cell) must not reuse cached stages
    # or artifacts; a redeclaration with the same spec must.
    fingerprint = fingerprinting.lenient_fingerprinter
    horizontal = _redeclare()
    assert fingerprint(horizontal) == fingerprint(_redeclare())
    assert fingerprint(horizontal) != fingerprint(
        _redeclare("class Redeclared(CartesianDimension, kind=DimensionKind.VERTICAL): ...")
    )
    assert fingerprint(horizontal) != fingerprint(_redeclare("class Redeclared(Dimension): ..."))
    assert fingerprinting.strict_fingerprinter(IDim) == fingerprinting.strict_fingerprinter(
        common.as_dimension_class(IDim.spec)
    )


def test_a_dimension_pickles_by_reference():
    # default pickling of a class; GT4Py stores and ships specs, which pickle by value
    assert pickle.loads(pickle.dumps(IDim)) is IDim
    assert pickle.loads(pickle.dumps(IDim.spec)) == IDim.spec


_SPEC_IN_ANOTHER_PROCESS = """
import pickle, sys
from gt4py.next import common, fingerprinting
spec = pickle.loads(sys.stdin.buffer.read())
fresh = common.DimensionSpec("IDim", module="m", is_cartesian_axis=True)
assert spec == fresh and hash(spec) == hash(fresh) and {fresh: 1}[spec] == 1
print(fingerprinting.strict_fingerprinter(spec))
"""


@pytest.mark.parametrize("hash_seed", ["1", "2"])
def test_a_spec_hashes_its_fields_in_every_process(hash_seed):
    # the hash is cached in the spec, but not pickled: string hashes differ between processes
    spec = DimensionSpec("IDim", module="m", is_cartesian_axis=True)
    result = subprocess.run(
        [sys.executable, "-c", _SPEC_IN_ANOTHER_PROCESS],
        input=pickle.dumps(spec),
        capture_output=True,
        env={**os.environ, "PYTHONHASHSEED": hash_seed},
        check=True,
    )
    assert result.stdout.decode().strip() == fingerprinting.strict_fingerprinter(spec)


def test_a_spec_is_equal_to_itself_and_its_copies():
    spec = DimensionSpec("IDim", module="m", is_cartesian_axis=True)
    assert spec == spec and copy.deepcopy(spec) == spec and copy.copy(spec) == spec
    assert hash(copy.deepcopy(spec)) == hash(spec)
    assert spec != dataclasses.replace(spec, module="n")


def test_a_made_class_is_a_new_class_statement_equivalent():
    made = types.new_class(
        "Made", (Dimension,), {}, lambda ns: ns.update(__module__=__name__, __qualname__="Made")
    )
    assert made.spec == DimensionSpec("Made", module=__name__)
