# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import copy
import dataclasses
import random
import sys
from typing import Any

import pytest

from gt4py.eve import concepts, datamodels, fingerprinting
from gt4py.eve.trees import CONTAINER_TREE

from eve_tests import definitions


@dataclasses.dataclass
class _DataclassModel:
    value: int
    transient: str = dataclasses.field(
        default="skip", metadata=fingerprinting.gt4py_metadata(fingerprint=False)
    )


@dataclasses.dataclass(frozen=True)
class _DataclassKey:
    value: str


@dataclasses.dataclass(slots=True)
class _SlottedDataclassModel:
    value: int
    transient: str = dataclasses.field(
        default="skip", metadata=fingerprinting.gt4py_metadata(fingerprint=False)
    )


@datamodels.datamodel(slots=False)
class _DatamodelModel:
    value: int
    transient: str = datamodels.field(
        default="skip", metadata=fingerprinting.gt4py_metadata(fingerprint=False)
    )


class TestFingerprintFieldMetadata:
    @pytest.mark.parametrize(
        "model_class", [_DataclassModel, _SlottedDataclassModel, _DatamodelModel]
    )
    def test_fields_marked_fingerprint_false_do_not_affect_fingerprint(self, model_class):
        assert fingerprinting.strict_fingerprinter(
            model_class(1, "foo")
        ) == fingerprinting.strict_fingerprinter(model_class(1, "bar"))

    @pytest.mark.parametrize(
        "model_class", [_DataclassModel, _SlottedDataclassModel, _DatamodelModel]
    )
    def test_other_fields_affect_fingerprint(self, model_class):
        assert fingerprinting.strict_fingerprinter(
            model_class(1, "foo")
        ) != fingerprinting.strict_fingerprinter(model_class(2, "foo"))

    def test_different_classes_with_equal_fields_differ(self):
        assert fingerprinting.strict_fingerprinter(
            _DataclassModel(1)
        ) != fingerprinting.strict_fingerprinter(_SlottedDataclassModel(1))


def test_content_branch_skips_nested_fields():
    tree = fingerprinting.STRICT_CONTENT_TREE.extended(
        {concepts.Node: lambda cls: fingerprinting.content_branch(cls, skip={"int_value"})}
    )
    node_a = definitions.make_compound_node(fixed=True)
    node_b = copy.deepcopy(node_a)
    node_b.simple.int_value += 1

    assert fingerprinting.fingerprint(node_a, tree) == fingerprinting.fingerprint(node_b, tree)
    assert fingerprinting.strict_fingerprinter(node_a) != fingerprinting.strict_fingerprinter(
        node_b
    )

    node_b.simple.str_value += "_other"
    assert fingerprinting.fingerprint(node_a, tree) != fingerprinting.fingerprint(node_b, tree)


class _SlottedList(list):
    __slots__ = ("extra",)


def test_slots_of_container_subclasses_are_fingerprinted():
    fingerprints = set()
    for extra in (None, 1, 2):
        obj = _SlottedList([1])
        if extra is not None:
            obj.extra = extra
        fingerprints.add(fingerprinting.strict_fingerprinter(obj))
    assert len(fingerprints) == 3


def test_fields_can_have_the_name_of_a_namespace_method():
    class Values(concepts.Node):
        values: Any
        items: Any = None

    make = fingerprinting.lenient_fingerprinter
    assert make(Values(values=1)) != make(Values(values=2))
    assert make(Values(values=1)) != make(Values(values=1, items=1))


def test_builtin_methods_are_fingerprinted_by_name():
    # The object of the method can change, or not have a fingerprint.
    before = fingerprinting.lenient_fingerprinter(random.random)
    random.random()
    assert fingerprinting.lenient_fingerprinter(random.random) == before
    assert fingerprinting.lenient_fingerprinter(sys.stdout.write)


def test_leaves_of_content_trees_must_be_primitive():
    tree = fingerprinting.STRICT_CONTENT_TREE.extended({_SlottedList: None})
    with pytest.raises(TypeError, match="'_SlottedList'.* primitive"):
        fingerprinting.fingerprint(_SlottedList(), tree)


def test_keys_of_content_trees_must_be_strings():
    with pytest.raises(TypeError, match="keys of a branch must be strings"):
        fingerprinting.fingerprint({1: 2}, CONTAINER_TREE)


def _module_level_func_a() -> None: ...


def _module_level_func_b() -> None: ...


class TestStrictFingerprinter:
    def test_returns_stable_string(self):
        fingerprint = fingerprinting.strict_fingerprinter({"a": 1})
        assert isinstance(fingerprint, str)
        assert fingerprint == fingerprinting.strict_fingerprinter({"a": 1})

    def test_dicts_are_order_independent(self):
        assert fingerprinting.strict_fingerprinter(
            {"a": 1, "b": 2}
        ) == fingerprinting.strict_fingerprinter({"b": 2, "a": 1})

    def test_sets_are_order_independent(self):
        assert fingerprinting.strict_fingerprinter(
            {1, 2, 3}
        ) == fingerprinting.strict_fingerprinter({3, 2, 1})

    def test_distinguishes_different_content(self):
        assert fingerprinting.strict_fingerprinter({"a": 1}) != fingerprinting.strict_fingerprinter(
            {"a": 2}
        )

    def test_locally_defined_namespace_subclasses_are_fingerprinted_by_content(self):
        # Frontend-valid constant namespaces (e.g. icon4py constants) are often
        # locally-defined `FrozenNamespace` subclasses reachable via closure
        # vars; they must be fingerprinted by content, not crash on the
        # non-importable local class.
        from gt4py.eve import utils as eve_utils

        def make_consts(a, b):
            class Consts(eve_utils.FrozenNamespace):
                pass

            return Consts(a=a, b=b)

        assert fingerprinting.strict_fingerprinter(
            make_consts(1, 2)
        ) == fingerprinting.strict_fingerprinter(make_consts(1, 2))
        assert fingerprinting.strict_fingerprinter(
            make_consts(1, 2)
        ) != fingerprinting.strict_fingerprinter(make_consts(1, 3))

    def test_container_subclass_instance_state_is_fingerprinted(self):
        # A builtin-container subclass carrying extra instance attributes must
        # not collapse to the same fingerprint as another instance with the same
        # items but different attributes (which would be a false cache hit).
        class TaggedDict(dict):
            tag: str

        a = TaggedDict({"x": 1})
        a.tag = "A"
        b = TaggedDict({"x": 1})
        b.tag = "B"
        same_as_a = TaggedDict({"x": 1})
        same_as_a.tag = "A"

        assert fingerprinting.strict_fingerprinter(a) != fingerprinting.strict_fingerprinter(b)
        assert fingerprinting.strict_fingerprinter(a) == fingerprinting.strict_fingerprinter(
            same_as_a
        )
        # Exact builtins (no instance `__dict__`) are unaffected.
        assert fingerprinting.strict_fingerprinter({"x": 1}) == fingerprinting.strict_fingerprinter(
            {"x": 1}
        )

    def test_dicts_keyed_by_types_are_order_independent(self):
        # Dicts keyed by types occur in compile-time metadata (e.g. argument descriptors).
        assert fingerprinting.strict_fingerprinter(
            {int: 1, str: 2}
        ) == fingerprinting.strict_fingerprinter({str: 2, int: 1})

    def test_types_are_fingerprinted_by_reference(self):
        # Regression for the `type` reducer that used to recurse infinitely: types nested in
        # containers must be fingerprinted by reference, deterministically and distinctly.
        assert fingerprinting.strict_fingerprinter(
            {"t": int}
        ) == fingerprinting.strict_fingerprinter({"t": int})
        assert fingerprinting.strict_fingerprinter(
            {"t": int}
        ) != fingerprinting.strict_fingerprinter({"t": str})

    def test_functions_are_fingerprinted_by_reference(self):
        # Importable, module-level functions are identified by their qualified name.
        foo = _module_level_func_a
        bar = _module_level_func_b
        assert fingerprinting.strict_fingerprinter(
            {"f": foo}
        ) == fingerprinting.strict_fingerprinter({"f": foo})
        assert fingerprinting.strict_fingerprinter(
            {"f": foo}
        ) != fingerprinting.strict_fingerprinter({"f": bar})

    def test_non_importable_callables_raise(self):
        # Locally defined and anonymous callables can share a qualified name with
        # distinct objects (e.g. each call of a factory produces a new closure named
        # `...<locals>.inner`, and every lambda is named `<lambda>`), so reducing
        # them by reference would silently collide. They must raise instead.
        def local_func() -> None: ...  # qualified name contains `<locals>`

        def make_closure(n: int):
            def inner() -> int:  # distinct objects, identical qualified name
                return n

            return inner

        # Two distinct closures that would otherwise collide by reference.
        assert make_closure(1) is not make_closure(2)

        for non_importable in (local_func, lambda: None, make_closure(1)):
            with pytest.raises(TypeError, match="not importable"):
                fingerprinting.strict_fingerprinter({"f": non_importable})

    def test_shadowed_globals_raise(self, monkeypatch):
        import sys

        # An object whose qualified name no longer resolves to itself (e.g. after
        # being redefined interactively) cannot be safely identified by that name.
        original = _module_level_func_a
        monkeypatch.setattr(sys.modules[__name__], "_module_level_func_a", _module_level_func_b)
        with pytest.raises(TypeError, match="not importable"):
            fingerprinting.strict_fingerprinter({"f": original})

    def test_modules_are_fingerprinted_by_reference(self):
        import os
        import sys

        # Modules are unpicklable by the pure-Python pickler unless reduced by reference.
        assert fingerprinting.strict_fingerprinter(
            {"m": os}
        ) == fingerprinting.strict_fingerprinter({"m": os})
        assert fingerprinting.strict_fingerprinter(
            {"m": os}
        ) != fingerprinting.strict_fingerprinter({"m": sys})

    def test_does_not_recurse_on_nested_types_modules_and_functions(self):
        import os

        # Regression: fingerprinting a built-in container holding types/modules/functions
        # used to raise RecursionError (and later TypeError); it must just produce a hash.
        payload = {"types": [int, str], "module": os, "nested": {float: ("x",)}}
        assert isinstance(fingerprinting.strict_fingerprinter(payload), str)

    def test_deep_structures_do_not_hit_the_recursion_limit(self):
        # Regression: lowered IR trees (and other inputs) can nest far deeper than
        # the Python recursion limit allows for recursive traversals.
        deeply_nested: tuple = ()
        for _ in range(100_000):
            deeply_nested = (deeply_nested,)
        assert isinstance(fingerprinting.strict_fingerprinter(deeply_nested), str)

        nested_dicts: dict = {}
        for _ in range(10_000):
            nested_dicts = {"k": nested_dicts}
        assert isinstance(fingerprinting.strict_fingerprinter(nested_dicts), str)

    def test_dicts_with_unorderable_keys_are_order_independent(self):
        # Dataclasses without `__lt__` (e.g. dimensions) occur as dict keys, for example
        # in user closure variables.
        i, j = _DataclassKey("I"), _DataclassKey("J")
        assert fingerprinting.strict_fingerprinter(
            {i: 1, j: 2}
        ) == fingerprinting.strict_fingerprinter({j: 2, i: 1})
        assert fingerprinting.strict_fingerprinter(
            {i: 1, j: 2}
        ) != fingerprinting.strict_fingerprinter({i: 2, j: 1})

    def test_fingerprint_is_a_function_of_value_not_identity(self):
        # Shared sub-objects and equal copies must produce the same fingerprint.
        d = {"a": 1}
        assert fingerprinting.strict_fingerprinter((d, d)) == fingerprinting.strict_fingerprinter(
            (d, dict(d))
        )

    def test_ordered_dicts_are_order_sensitive(self):
        import collections

        # Unlike `dict`, `collections.OrderedDict` equality is order-sensitive,
        # so differently ordered instances must not collide.
        od1 = collections.OrderedDict([("a", 1), ("b", 2)])
        od2 = collections.OrderedDict([("b", 2), ("a", 1)])
        assert od1 != od2
        assert fingerprinting.strict_fingerprinter(od1) != fingerprinting.strict_fingerprinter(od2)

    def test_defaultdict_factories_are_fingerprinted(self):
        import collections

        # The `default_factory` is part of a `defaultdict`'s observable behavior.
        dd_int = collections.defaultdict(int, {"a": 1})
        assert fingerprinting.strict_fingerprinter(dd_int) == fingerprinting.strict_fingerprinter(
            collections.defaultdict(int, {"a": 1})
        )
        assert fingerprinting.strict_fingerprinter(dd_int) != fingerprinting.strict_fingerprinter(
            collections.defaultdict(list, {"a": 1})
        )
        # A `defaultdict` is also distinguished from a plain `dict` with equal items.
        assert fingerprinting.strict_fingerprinter(dd_int) != fingerprinting.strict_fingerprinter(
            {"a": 1}
        )
        # The items contribution remains order-insensitive.
        assert fingerprinting.strict_fingerprinter(
            collections.defaultdict(int, {"a": 1, "b": 2})
        ) == fingerprinting.strict_fingerprinter(collections.defaultdict(int, {"b": 2, "a": 1}))

    def test_distinguishes_equal_values_of_different_types(self):
        assert fingerprinting.strict_fingerprinter(True) != fingerprinting.strict_fingerprinter(1)
        assert fingerprinting.strict_fingerprinter(1) != fingerprinting.strict_fingerprinter(1.0)
        assert fingerprinting.strict_fingerprinter((1, 2)) != fingerprinting.strict_fingerprinter(
            [1, 2]
        )
        assert fingerprinting.strict_fingerprinter("1") != fingerprinting.strict_fingerprinter(b"1")

    def test_self_referential_structures_are_supported(self):
        # E.g. module-level recursive functions appear in their own closure variables.
        cyclic_a: dict = {"value": 1}
        cyclic_a["self"] = cyclic_a
        cyclic_b: dict = {"value": 1}
        cyclic_b["self"] = cyclic_b
        assert fingerprinting.strict_fingerprinter(cyclic_a) == fingerprinting.strict_fingerprinter(
            cyclic_b
        )

        cyclic_c: dict = {"value": 2}
        cyclic_c["self"] = cyclic_c
        assert fingerprinting.strict_fingerprinter(cyclic_a) != fingerprinting.strict_fingerprinter(
            cyclic_c
        )

    def test_enums_are_fingerprinted_by_content(self):
        import enum

        # Enum classes (commonly defined locally, e.g. as DSL constants) are
        # fingerprinted by their member content, not by reference.
        def make_enum(pi):
            class Constants(enum.Enum):
                PI = pi
                E = 2.718

            return Constants

        c1, c2, c3 = make_enum(3.142), make_enum(3.142), make_enum(3.0)
        assert fingerprinting.strict_fingerprinter(c1) == fingerprinting.strict_fingerprinter(c2)
        assert fingerprinting.strict_fingerprinter(c1) != fingerprinting.strict_fingerprinter(c3)
        assert fingerprinting.strict_fingerprinter(c1.PI) == fingerprinting.strict_fingerprinter(
            c2.PI
        )
        assert fingerprinting.strict_fingerprinter(c1.PI) != fingerprinting.strict_fingerprinter(
            c3.PI
        )

        # Mixin-based enums dispatch to the enum handler, not the value type.
        class Device(enum.IntEnum):
            CPU = 0
            GPU = 1

        assert fingerprinting.strict_fingerprinter(
            Device.CPU
        ) != fingerprinting.strict_fingerprinter(0)
        assert fingerprinting.strict_fingerprinter(
            Device.CPU
        ) != fingerprinting.strict_fingerprinter(Device.GPU)

        # The value of a member can have more than the primitive base class.
        def make_int_enum(label):
            class Level(int, enum.Enum):
                LOW = (1, label)

                def __new__(cls, number, label):
                    obj = int.__new__(cls, number)
                    obj._value_ = (number, label)
                    return obj

            return Level

        assert fingerprinting.strict_fingerprinter(
            make_int_enum("a").LOW
        ) != fingerprinting.strict_fingerprinter(make_int_enum("b").LOW)

    def test_ndarray_content_is_fingerprinted(self):
        import numpy as np

        a = np.array([[1, 2], [3, 4]], dtype=np.int32)
        b = np.array([[1, 2], [3, 4]], dtype=np.int32)
        assert fingerprinting.strict_fingerprinter(a) == fingerprinting.strict_fingerprinter(b)
        assert fingerprinting.strict_fingerprinter(a) != fingerprinting.strict_fingerprinter(a.T)
        assert fingerprinting.strict_fingerprinter(a) != fingerprinting.strict_fingerprinter(
            a.astype(np.int64)
        )

    def test_copyreg_dispatch_table_reducers_are_honored(self):
        import numpy as np

        # NumPy ufuncs (e.g. in DSL closure variables) only pickle through their
        # `copyreg.dispatch_table` reducer; their direct `__reduce_ex__` raises.
        assert fingerprinting.strict_fingerprinter(np.cbrt) == fingerprinting.strict_fingerprinter(
            np.cbrt
        )
        assert fingerprinting.strict_fingerprinter(np.cbrt) != fingerprinting.strict_fingerprinter(
            np.sqrt
        )


class TestLenientFingerprinter:
    def test_agrees_with_strict_fingerprinter_on_importable_objects(self):
        # The lenient fingerprinter only relaxes the by-reference rules, so for
        # a graph without non-importable objects it must produce the exact same
        # fingerprint as the strict one (no spurious cache invalidation when a
        # step graph switches between the two).
        import os

        payload = {"f": _module_level_func_a, "t": int, "m": os, "vals": [1, "x", (2.0,)]}
        assert fingerprinting.lenient_fingerprinter(payload) == fingerprinting.strict_fingerprinter(
            payload
        )

    def test_non_importable_callables_are_fingerprinted_structurally(self):
        # Lambdas and closures have no identifying qualified name; the lenient
        # fingerprinter hashes them by their code and captured closure instead
        # of raising (valid for single-process, in-memory keys).
        def make_closure(n):
            def inner(x):
                return x + n

            return inner

        # Same body and captured value → equal; different captured value → different.
        assert fingerprinting.lenient_fingerprinter(
            make_closure(1)
        ) == fingerprinting.lenient_fingerprinter(make_closure(1))
        assert fingerprinting.lenient_fingerprinter(
            make_closure(1)
        ) != fingerprinting.lenient_fingerprinter(make_closure(2))

        # Different bodies → different; byte-identical bodies → equal (location
        # is irrelevant for an in-memory step graph, unlike frontend keys).
        assert fingerprinting.lenient_fingerprinter(
            lambda x: x + 1
        ) != fingerprinting.lenient_fingerprinter(lambda x: x + 2)
        assert fingerprinting.lenient_fingerprinter(
            lambda x: x + 1
        ) == fingerprinting.lenient_fingerprinter(lambda x: x + 1)

    def test_dynamically_created_types_do_not_raise(self):
        # A locally-defined class (qualified name contains `<locals>`, hence not
        # importable) reached as a value -- e.g. a `unittest.mock.Mock` subclass
        # -- is identified by its qualified name instead of crashing.
        def make_class():
            class Dynamic:
                pass

            return Dynamic

        first, second = make_class(), make_class()
        assert isinstance(fingerprinting.lenient_fingerprinter({"t": first}), str)
        assert fingerprinting.lenient_fingerprinter(
            {"t": first}
        ) == fingerprinting.lenient_fingerprinter({"t": second})

    def test_strict_fingerprinter_still_rejects_non_importable_callables(self):
        # The durability split is enforced: the strict fingerprinter (the one
        # that keys persistent, cross-process caches) keeps raising.
        with pytest.raises(TypeError, match="not importable"):
            fingerprinting.strict_fingerprinter(lambda: None)
