# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Attempt-1 differential checks and paired interleaved timings."""

from __future__ import annotations

import abc
import collections
import collections.abc
import dataclasses
import datetime
import functools
import gc
import json
import os
import platform
import statistics
import sys
import time
import typing
from pathlib import Path

from gt4py import eve
from gt4py.eve import tree_codec, trees

# Keep imports consistent with the public GT4Py package used by the workload module.
from gt4py.next import utils
from gt4py.next.named_collections import tree_map_named_collection
from gt4py.next.type_system import type_info, type_specifications as ts

from . import consumers, workloads


def increment(value):
    return value + 1


def identity(value):
    return value


def duplicate(value):
    return (value, value)


def walk_signature(iterable, *, items):
    if items:
        return [(key, type(value).__name__, id(value)) for key, value in iterable]
    return [(type(value).__name__, id(value)) for value in iterable]


@dataclasses.dataclass
class Inner:
    a: float
    b: float


@dataclasses.dataclass
class Outer:
    x: Inner
    y: tuple[float, Inner]
    z: float


class NT(typing.NamedTuple):
    a: float
    b: tuple[float, float]


class Flat:
    """Committee-style wide tree whose values and items walks both do real work."""

    def __init__(self, size):
        self.children = list(range(size))

    def iter_children_values(self):
        return iter(self.children)

    def iter_children_items(self):
        return enumerate(self.children)


def tuple_type(width, depth):
    scalar = ts.ScalarType(kind=ts.ScalarKind.FLOAT64)
    if depth == 0:
        return scalar
    return ts.TupleType(types=[tuple_type(width, depth - 1) for _ in range(width)])


def dispatch_contract_checks():
    checks = 0

    @functools.singledispatch
    def fallback(node):
        return ()

    wrapped = tree_codec.memoize_dispatch(fallback)

    class Direct:
        pass

    direct = Direct()
    assert wrapped(direct) == ()
    wrapped.register(Direct)(lambda node: (node,))
    assert wrapped(direct)[0] is direct
    checks += 2

    class Decorated:
        pass

    decorated = Decorated()

    @wrapped.register(Decorated)
    def visit_decorated(node):
        return (node,)

    assert wrapped(decorated)[0] is decorated
    checks += 1

    dynamic_type = type("DynamicLeaf", (), {})
    dynamic = dynamic_type()
    key = id(dynamic_type)
    assert wrapped(dynamic) == ()
    del dynamic_type, dynamic
    gc.collect()
    assert key not in wrapped.memo
    checks += 1

    class VirtualBase(abc.ABC):  # noqa: B024  # Test-only registration token owner.
        pass

    @functools.singledispatch
    def virtual_fallback(node):
        return "default"

    @virtual_fallback.register(VirtualBase)
    def visit_virtual(node):
        return "virtual"

    virtual = tree_codec.memoize_dispatch(virtual_fallback)

    class VirtualChild:
        pass

    child = VirtualChild()
    assert virtual(child) == "default"
    VirtualBase.register(VirtualChild)
    assert virtual(child) == "virtual"
    checks += 2

    @functools.singledispatch
    def union_fallback(node):
        return "default"

    union_dispatch = tree_codec.memoize_dispatch(union_fallback)

    class UnionA:
        pass

    class UnionB:
        pass

    union_a, union_b = UnionA(), UnionB()
    assert union_dispatch(union_a) == union_dispatch(union_b) == "default"

    @union_dispatch.register(UnionA | UnionB)
    def visit_union(node):
        return "union"

    assert union_dispatch(union_a) == union_dispatch(union_b) == "union"
    checks += 2

    @functools.singledispatch
    def alias_fallback(node):
        return "default"

    original_alias = alias_fallback.register
    alias_dispatch = tree_codec.memoize_dispatch(alias_fallback)

    class AliasType:
        pass

    aliased = AliasType()
    assert alias_dispatch(aliased) == "default"
    original_alias(AliasType)(lambda node: "alias")
    assert alias_dispatch(aliased) == "alias"
    original_alias(AliasType)(lambda node: "replacement")
    assert alias_dispatch(aliased) == "replacement"
    checks += 3

    @functools.singledispatch
    def sequence_fallback(node):
        return "default"

    @sequence_fallback.register(collections.abc.Sequence)
    def sequence_alias(node):
        return "old"

    original_sequence_alias = sequence_fallback.register
    sequence_dispatch = tree_codec.memoize_dispatch(sequence_fallback)
    assert sequence_dispatch([1]) == "old"
    original_sequence_alias(collections.abc.Sequence)(lambda node: "new")
    assert sequence_dispatch([1]) == "new"
    checks += 2
    return checks


def paired(operation, current, candidate, repeats):
    current()
    candidate()
    current_samples = []
    candidate_samples = []
    ratios = []
    differences = []
    for pair in range(repeats):
        callbacks = (("current", current), ("candidate", candidate))
        if pair % 2:
            callbacks = tuple(reversed(callbacks))
        elapsed = {}
        for name, callback in callbacks:
            gc.collect()
            start = time.perf_counter_ns()
            callback()
            elapsed[name] = time.perf_counter_ns() - start
        current_ns = elapsed["current"]
        candidate_ns = elapsed["candidate"]
        current_samples.append(current_ns)
        candidate_samples.append(candidate_ns)
        ratios.append(candidate_ns / current_ns)
        differences.append(candidate_ns - current_ns)

    def pack(samples):
        return {
            "median_ms": statistics.median(samples) / 1e6,
            "min_ms": min(samples) / 1e6,
            "max_ms": max(samples) / 1e6,
            "samples_ms": [sample / 1e6 for sample in samples],
        }

    return {
        "operation": operation,
        "pairs": repeats,
        "current": pack(current_samples),
        "candidate": pack(candidate_samples),
        "paired_ratio_median": statistics.median(ratios),
        "paired_ratio_min": min(ratios),
        "paired_ratio_max": max(ratios),
        "paired_difference_median_ms": statistics.median(differences) / 1e6,
        "candidate_faster_pairs": sum(ratio < 1 for ratio in ratios),
    }


def focused_paired(operation, current, candidate, repeats, inner):
    for _ in range(3):
        current()
        candidate()
    ratios = []
    current_per_call = []
    candidate_per_call = []
    for pair in range(repeats):
        order = [current, candidate] if pair % 2 == 0 else [candidate, current]
        elapsed = []
        for callback in order + order[::-1]:
            gc.collect()
            gc.disable()
            start = time.perf_counter_ns()
            for _ in range(inner):
                callback()
            elapsed.append(time.perf_counter_ns() - start)
            gc.enable()
        if pair % 2 == 0:
            current_total = elapsed[0] + elapsed[3]
            candidate_total = elapsed[1] + elapsed[2]
        else:
            candidate_total = elapsed[0] + elapsed[3]
            current_total = elapsed[1] + elapsed[2]
        ratios.append(candidate_total / current_total)
        current_per_call.append(current_total / (2 * inner))
        candidate_per_call.append(candidate_total / (2 * inner))

    import random

    rng = random.Random(999)
    bootstrap_medians = sorted(
        statistics.median([rng.choice(ratios) for _ in ratios]) for _ in range(2000)
    )
    return {
        "operation": operation,
        "pairs": repeats,
        "inner_calls": inner,
        "median_ratio": statistics.median(ratios),
        "min_ratio": min(ratios),
        "max_ratio": max(ratios),
        "ci95": [
            bootstrap_medians[round(0.025 * len(bootstrap_medians))],
            bootstrap_medians[round(0.975 * len(bootstrap_medians)) - 1],
        ],
        "candidate_faster_pairs": sum(ratio < 1 for ratio in ratios),
        "current_per_call_ms_median": statistics.median(current_per_call) / 1e6,
        "candidate_per_call_ms_median": statistics.median(candidate_per_call) / 1e6,
        "ratios": ratios,
    }


def differential(programs, value_cases):
    checks = 0
    for program in programs:
        for name, current, candidate in (
            ("pre-values", trees.pre_walk_values, consumers.pre_walk_values),
            ("pre-items", trees.pre_walk_items, consumers.pre_walk_items),
            ("post-items", trees.post_walk_items, consumers.post_walk_items),
            ("post-values-legacy", trees.post_walk_values, consumers.post_walk_values),
            (
                "pre-values-accelerated",
                trees.pre_walk_values,
                consumers.accelerated_pre_walk_values,
            ),
            (
                "pre-items-accelerated",
                trees.pre_walk_items,
                consumers.accelerated_pre_walk_items,
            ),
            (
                "post-items-accelerated",
                trees.post_walk_items,
                consumers.accelerated_post_walk_items,
            ),
        ):
            items = "items" in name
            assert walk_signature(current(program), items=items) == walk_signature(
                candidate(program), items=items
            ), name
            checks += 1

        for name, current, candidate in (
            ("pre-values", trees.pre_walk_values, consumers.pre_walk_values),
            ("pre-items", trees.pre_walk_items, consumers.pre_walk_items),
            ("post-items", trees.post_walk_items, consumers.post_walk_items),
            ("post-values", trees.post_walk_values, consumers.post_walk_values),
        ):
            assert walk_signature(current(program), items="items" in name) == walk_signature(
                candidate(node=program), items="items" in name
            )
            checks += 1

        assert len(list(consumers.bfs_walk_items(node=Flat(3)))) == 4
        assert len(list(consumers.bfs_walk_values(node=Flat(3)))) == 4
        checks += 2

        rebuilt = eve.NodeTranslator().visit(program)
        codec_rebuilt = consumers.CodecTranslator().visit(program)
        main_accelerated = consumers.MainAcceleratedTranslator().visit(program)
        assert rebuilt == codec_rebuilt == main_accelerated == program
        checks += 1

        class DeleteCurrent(eve.NodeTranslator):
            def visit_Literal(self, node):
                return eve.NOTHING

        class DeleteCodec(consumers.CodecTranslator):
            def visit_Literal(self, node):
                return eve.NOTHING

        deleted_current = DeleteCurrent().visit(program)
        deleted_codec = DeleteCodec().visit(program)
        assert deleted_current == deleted_codec
        assert len(list(trees.pre_walk_values(deleted_codec))) < len(
            list(trees.pre_walk_values(program))
        )
        checks += 1

    for _, value in value_cases["bfs"]:
        assert walk_signature(trees.bfs_walk_items(value), items=True) == walk_signature(
            consumers.bfs_walk_items(value), items=True
        )
        assert walk_signature(trees.bfs_walk_values(value), items=False) == walk_signature(
            consumers.bfs_walk_values(value), items=False
        )
        assert walk_signature(trees.bfs_walk_items(value), items=True) == walk_signature(
            consumers.accelerated_bfs_walk_items(value), items=True
        )
        assert walk_signature(trees.bfs_walk_values(value), items=False) == walk_signature(
            consumers.accelerated_bfs_walk_values(value), items=False
        )
        checks += 4

    inc = increment
    for _, value in value_cases["map"]:
        assert consumers.tree_map(inc)(value) == utils.tree_map(inc)(value)
        checks += 1
        assert consumers.tree_map(lambda x, path: (x, path), with_path_arg=True)(
            value
        ) == utils.tree_map(lambda x, path: (x, path), with_path_arg=True)(value)
        checks += 1
        assert consumers.tree_map(lambda x: (x, x), unpack=True)(value) == utils.tree_map(
            lambda x: (x, x), unpack=True
        )(value)
        checks += 1

    for _, value in value_cases["unpack_map"]:
        assert consumers.tree_map(lambda x: (x, x), unpack=True)(value) == utils.tree_map(
            lambda x: (x, x), unpack=True
        )(value)
        checks += 1

    for _, value in value_cases["type_map"]:
        assert consumers.tree_map_type(lambda x: x)(value) == type_info.tree_map_type(lambda x: x)(
            value
        )
        checks += 1

    for _, value in value_cases["named_map"]:
        assert consumers.tree_map_named_collection(inc)(value) == tree_map_named_collection(inc)(
            value
        )
        checks += 1

    class AnyNode(eve.Node):
        value: typing.Any
        children: list[typing.Any]

    class InitFalseNode(eve.Node):
        visible: int
        hidden: int = eve.field(default=3, init=False)

    class Structural:
        def __init__(self, children):
            self.children = children

        def iter_children_values(self):
            return iter(self.children)

        def iter_children_items(self):
            return enumerate(self.children)

    class AddCurrent(eve.NodeTranslator):
        def visit_int(self, node, **kwargs):
            return node + 1

    class AddCodec(consumers.CodecTranslator):
        def visit_int(self, node, **kwargs):
            return node + 1

    def translation_outcome(translator_type, value, **kwargs):
        try:
            translated = translator_type().visit(value, **kwargs)
            return ("ok", type(translated), repr(translated))
        except Exception as error:
            return (type(error).__name__, str(error))

    edge_values = [
        [1],
        (1,),
        {1},
        frozenset({1}),
        {"key": 1},
        collections.OrderedDict(key=1),
        NT(1.0, (2.0, 3.0)),
        collections.defaultdict(int, key=1),
        InitFalseNode(visible=1),
    ]
    for value in edge_values:
        assert translation_outcome(AddCurrent, value) == translation_outcome(AddCodec, value)
        checks += 1

    structural = Structural([1, Structural([2])])
    assert list(consumers.pre_walk_values(structural)) == list(trees.pre_walk_values(structural))
    current_structural = AddCurrent().visit(structural)
    codec_structural = AddCodec().visit(structural)
    assert current_structural.children[0] == codec_structural.children[0] == 1
    assert current_structural.children[1].children == codec_structural.children[1].children == [2]
    checks += 2

    class KeepCurrent(eve.NodeTranslator):
        PRESERVED_ANNEX_ATTRS = ("keep",)

    class KeepCodec(consumers.CodecTranslator):
        PRESERVED_ANNEX_ATTRS = ("keep",)

    annexed = AnyNode(value=1, children=[])
    annexed.annex.keep = object()
    annexed.annex.drop = object()
    current_annexed = KeepCurrent().visit(annexed)
    codec_annexed = KeepCodec().visit(annexed)
    assert codec_annexed.annex.keep is annexed.annex.keep
    assert current_annexed.annex.keep is annexed.annex.keep
    assert "drop" not in codec_annexed.annex.__dict__
    assert "drop" not in current_annexed.annex.__dict__
    checks += 1

    @dataclasses.dataclass
    class Opaque:
        payload: list[int]

    shared_mutable = Opaque(payload=[1])
    shared_owner = AnyNode(value=shared_mutable, children=[shared_mutable])
    current_shared = eve.NodeTranslator().visit(shared_owner)
    codec_shared = consumers.CodecTranslator().visit(shared_owner)
    assert current_shared.value is not current_shared.children[0]
    assert codec_shared.value is not codec_shared.children[0]
    current_shared_memo = eve.NodeTranslator().visit(shared_owner, __memo__={})
    codec_shared_memo = consumers.CodecTranslator().visit(shared_owner, __memo__={})
    assert current_shared_memo.value is current_shared_memo.children[0]
    assert codec_shared_memo.value is codec_shared_memo.children[0]
    checks += 2

    shared_node = AnyNode(value=1, children=[])
    node_pair = (shared_node, shared_node)
    current_pair = eve.NodeTranslator().visit(node_pair)
    codec_pair = consumers.CodecTranslator().visit(node_pair)
    assert current_pair[0] is not current_pair[1]
    assert codec_pair[0] is not codec_pair[1]
    checks += 1

    rebuilt_node = tree_codec.rebuild(
        AnyNode(value=1, children=[]),
        tree_codec.StructureKind.NODE,
        {"value": 2, "children": []},
        eve.NodeTranslator(),
    )
    assert rebuilt_node.value == 2
    assert tree_codec.rebuild(
        (1, 2), tree_codec.StructureKind.SEQUENCE_OR_SET, [2, 3], eve.NodeTranslator()
    ) == (2, 3)
    assert tree_codec.rebuild(
        {"a": 1}, tree_codec.StructureKind.MAPPING, {"a": 2}, eve.NodeTranslator()
    ) == {"a": 2}
    value_policy = consumers._ValuePolicy(lambda _, elements: tuple(elements))
    assert tree_codec.rebuild(
        (1, 2), tree_codec.StructureKind.COLLECTION, [2, 3], value_policy
    ) == (2, 3)
    specialized_collection = tree_codec.StructureKind.COLLECTION.specialize(value_policy)
    assert specialized_collection((1, 2), [2, 3]) == tree_codec.rebuild(
        (1, 2), tree_codec.StructureKind.COLLECTION, [2, 3], value_policy
    )
    try:
        tree_codec.StructureKind.NODE.specialize(eve.NodeTranslator())
    except TypeError:
        pass
    else:
        raise AssertionError("non-collection specialization unexpectedly succeeded")
    checks += 2
    opaque_original = Opaque(payload=[1])
    opaque_copy = tree_codec.rebuild(
        opaque_original, tree_codec.StructureKind.OPAQUE, (), eve.NodeTranslator()
    )
    assert opaque_copy == opaque_original and opaque_copy is not opaque_original
    assert opaque_copy.payload is not opaque_original.payload
    checks += 5

    class DeleteCurrent(eve.NodeTranslator):
        def visit_int(self, node, **kwargs):
            return eve.NOTHING

    class DeleteCodec(consumers.CodecTranslator):
        def visit_int(self, node, **kwargs):
            return eve.NOTHING

    assert DeleteCurrent().visit((1, None, 2)) == DeleteCodec().visit((1, None, 2)) == (None,)
    assert translation_outcome(DeleteCurrent, {1: 2}) == translation_outcome(DeleteCodec, {1: 2})
    checks += 2

    return checks


def main():
    repeats_walk = int(os.environ.get("REBUTTAL_WALK_PAIRS", "15"))
    repeats_value = int(os.environ.get("REBUTTAL_VALUE_PAIRS", "15"))
    focused_repeats = int(os.environ.get("REBUTTAL_FOCUSED_PAIRS", "30"))
    programs = [("small_gtir", workloads.small_gtir()), ("real_gtir", workloads.real_gtir())]
    outer = Outer(Inner(1.0, 2.0), (3.0, Inner(4.0, 5.0)), 6.0)
    value_cases = {
        "map": [("three", ((1.0, 2.0), 3.0)), ("depth4", workloads.nested_tuple(3, 4))],
        "type_map": [
            ("type22", tuple_type(2, 2)),
            ("type34", tuple_type(3, 4)),
            ("type26", tuple_type(2, 6)),
        ],
        "named_map": [("dataclass", outer), ("namedtuple", NT(1.0, (2.0, 3.0)))],
        "unpack_map": [
            ("depth4", workloads.nested_tuple(3, 4)),
            ("depth6", workloads.nested_tuple(3, 6)),
        ],
        "bfs": [("bfs250", Flat(250)), ("bfs900", Flat(900))],
        "bfs_values_shallow": [("tuple-leaf", (1.0, 2.0, 3.0))],
    }
    started = datetime.datetime.now(datetime.UTC).isoformat()
    result = {
        "attempt": 4,
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "started_utc": started,
        "loadavg_start": os.getloadavg(),
        "workload_items": {
            name: len(list(trees.pre_walk_values(program))) for name, program in programs
        },
        "differential_checks": differential(programs, value_cases) + dispatch_contract_checks(),
        "results": {},
    }

    for program_name, program in programs:
        rows = []
        for name, current, candidate in (
            ("pre-values", trees.pre_walk_values, consumers.pre_walk_values),
            ("pre-items", trees.pre_walk_items, consumers.pre_walk_items),
            ("post-items", trees.post_walk_items, consumers.post_walk_items),
            ("post-values-legacy", trees.post_walk_values, consumers.post_walk_values),
        ):
            rows.append(
                paired(
                    name,
                    lambda current=current, program=program: list(current(program)),
                    lambda candidate=candidate, program=program: list(candidate(program)),
                    repeats_walk,
                )
            )
        rows.append(
            paired(
                "identity-rebuild",
                lambda program=program: eve.NodeTranslator().visit(program),
                lambda program=program: consumers.CodecTranslator().visit(program),
                repeats_walk,
            )
        )
        result["results"][program_name] = rows

        both_rows = []
        for name, current, candidate in (
            (
                "pre-values",
                consumers.accelerated_pre_walk_values,
                consumers.pre_walk_values,
            ),
            (
                "pre-items",
                consumers.accelerated_pre_walk_items,
                consumers.pre_walk_items,
            ),
            (
                "post-items",
                consumers.accelerated_post_walk_items,
                consumers.post_walk_items,
            ),
            (
                "post-values-legacy",
                trees.post_walk_values,
                consumers.post_walk_values,
            ),
        ):
            both_rows.append(
                paired(
                    name,
                    lambda current=current, program=program: list(current(program)),
                    lambda candidate=candidate, program=program: list(candidate(program)),
                    repeats_walk,
                )
            )
        both_rows.append(
            paired(
                "identity-rebuild",
                lambda program=program: consumers.MainAcceleratedTranslator().visit(program),
                lambda program=program: consumers.CodecTranslator().visit(program),
                repeats_walk,
            )
        )
        result["results"][f"both-memo-{program_name}"] = both_rows

    inc = increment
    for case_name, value in value_cases["map"]:
        result["results"][f"tree_map-{case_name}"] = [
            focused_paired(
                "tree_map/fresh",
                lambda value=value: utils.tree_map(inc)(value),
                lambda value=value: consumers.tree_map(inc)(value),
                focused_repeats,
                200,
            )
        ]
        current_map = utils.tree_map(inc)
        candidate_map = consumers.tree_map(inc)
        result["results"][f"tree_map_persistent-{case_name}"] = [
            focused_paired(
                "tree_map/persistent",
                lambda current_map=current_map, value=value: current_map(value),
                lambda candidate_map=candidate_map, value=value: candidate_map(value),
                focused_repeats,
                200,
            )
        ]
    for case_name, value in value_cases["type_map"]:
        result["results"][f"tree_map_type-{case_name}"] = [
            focused_paired(
                "tree_map_type/fresh",
                lambda value=value: type_info.tree_map_type(identity)(value),
                lambda value=value: consumers.tree_map_type(identity)(value),
                focused_repeats,
                200,
            )
        ]
    for case_name, value in value_cases["named_map"]:
        current_named = tree_map_named_collection(inc)
        candidate_named = consumers.tree_map_named_collection(inc)
        result["results"][f"tree_map_named_collection-{case_name}"] = [
            focused_paired(
                "tree_map_named_collection/persistent",
                lambda current_named=current_named, value=value: current_named(value),
                lambda candidate_named=candidate_named, value=value: candidate_named(value),
                focused_repeats,
                200,
            )
        ]
        result["results"][f"tree_map_named_collection-fresh-{case_name}"] = [
            focused_paired(
                "tree_map_named_collection/fresh",
                lambda value=value: tree_map_named_collection(inc)(value),
                lambda value=value: consumers.tree_map_named_collection(inc)(value),
                focused_repeats,
                200,
            )
        ]
    for case_name, value in value_cases["unpack_map"]:
        result["results"][f"tree_map-unpack-{case_name}"] = [
            focused_paired(
                "tree_map(unpack=True)/fresh",
                lambda value=value: utils.tree_map(duplicate, unpack=True)(value),
                lambda value=value: consumers.tree_map(duplicate, unpack=True)(value),
                focused_repeats,
                20,
            )
        ]
    for case_name, value in value_cases["bfs_values_shallow"]:
        result["results"][f"bfs-values-{case_name}"] = [
            focused_paired(
                "bfs-values/shallow",
                lambda value=value: list(trees.bfs_walk_values(value)),
                lambda value=value: list(consumers.bfs_walk_values(value)),
                focused_repeats,
                200,
            )
        ]
    for case_name, value in value_cases["bfs"]:
        result["results"][case_name] = [
            paired(
                "bfs-items",
                lambda value=value: list(trees.bfs_walk_items(value)),
                lambda value=value: list(consumers.bfs_walk_items(value)),
                repeats_value,
            ),
            paired(
                "bfs-values",
                lambda value=value: list(trees.bfs_walk_values(value)),
                lambda value=value: list(consumers.bfs_walk_values(value)),
                repeats_value,
            ),
        ]
        result["results"][f"both-memo-{case_name}"] = [
            paired(
                "bfs-items",
                lambda value=value: list(consumers.accelerated_bfs_walk_items(value)),
                lambda value=value: list(consumers.bfs_walk_items(value)),
                repeats_value,
            ),
            paired(
                "bfs-values",
                lambda value=value: list(consumers.accelerated_bfs_walk_values(value)),
                lambda value=value: list(consumers.bfs_walk_values(value)),
                repeats_value,
            ),
        ]

    result["loadavg_end"] = os.getloadavg()
    result["finished_utc"] = datetime.datetime.now(datetime.UTC).isoformat()
    output = Path(__file__).parent / "results" / "attempt4.json"
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Differential checks: {result['differential_checks']} passed")
    print(f"Host load: {result['loadavg_start']} -> {result['loadavg_end']}")
    for workload, rows in result["results"].items():
        for row in rows:
            if "median_ratio" in row:
                print(
                    f"{workload:45s} {row['operation']:29s} "
                    f"current={row['current_per_call_ms_median']:.6f}ms "
                    f"candidate={row['candidate_per_call_ms_median']:.6f}ms "
                    f"ratio={row['median_ratio']:.3f} CI95={row['ci95']} "
                    f"pairs={row['pairs']} inner={row['inner_calls']}"
                )
                continue
            print(
                f"{workload:45s} {row['operation']:25s} "
                f"current={row['current']['median_ms']:.4f}ms "
                f"candidate={row['candidate']['median_ms']:.4f}ms "
                f"ratio={row['paired_ratio_median']:.3f} "
                f"[{row['paired_ratio_min']:.3f},{row['paired_ratio_max']:.3f}] "
                f"pairs={row['pairs']}"
            )
    print(output)


if __name__ == "__main__":
    main()
