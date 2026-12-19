# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Corpus and recorders for the `gt4py.next` tree-handling contract tests (EXP-01).

Counterpart of `eve_tests/unit_tests/tree_contracts_corpus.py`: records the behavior of the eve
walks/visitors/translators on a real FOAST and a real GTIR program, and of the value-tree helpers
(`tree_map` family, `flatten_nested_tuple`, `equalize_tuple_structure`, `primitive_constituents`).
Run as a script to (re)generate the data: `python tree_contracts_next_corpus.py out.json`.
"""

from __future__ import annotations

import collections
import dataclasses
import hashlib
import json
import subprocess
import sys
import textwrap
from typing import Any, Callable, NamedTuple

import numpy as np

import gt4py.next as gtx
from gt4py import eve
from gt4py.eve import trees
from gt4py.next import named_collections, utils
from gt4py.next.ffront.foast_to_gtir import FieldOperatorLowering
from gt4py.next.ffront.func_to_foast import FieldOperatorParser
from gt4py.next.type_system import type_info, type_specifications as ts


IDim = gtx.Dimension("IDim")
Ioff = gtx.FieldOffset("Ioff", source=IDim, target=(IDim,))


def _try(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except BaseException as e:  # noqa: BLE001
        return {"raises": type(e).__name__}


# -- real programs ------------------------------------------------------------------------------


def _lap(
    a: gtx.Field[[IDim], gtx.float64], b: gtx.Field[[IDim], gtx.float64]
) -> gtx.Field[[IDim], gtx.float64]:
    t = a + b
    return t * 2.0 + a(Ioff[1])


def _tup(
    a: gtx.Field[[IDim], gtx.float64], b: gtx.Field[[IDim], gtx.float64]
) -> tuple[gtx.Field[[IDim], gtx.float64], gtx.Field[[IDim], gtx.float64]]:
    return a + 1.0, b * a


def real_programs() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, fun in (("lap", _lap), ("tup", _tup)):
        foast = FieldOperatorParser.apply_to_function(fun)
        out[f"foast/{name}"] = foast
        out[f"gtir/{name}"] = FieldOperatorLowering.apply(foast)
    return out


def _desc(v: Any) -> str:
    if isinstance(v, eve.Node):
        return type(v).__name__
    if isinstance(v, (list, tuple, set, dict)):
        return f"{type(v).__name__}[{len(v)}]"
    return type(v).__name__


class _CountVisits(eve.NodeVisitor):
    def __init__(self) -> None:
        self.by_class: collections.Counter[str] = collections.Counter()

    def generic_visit(self, node: Any, **kwargs: Any) -> Any:
        self.by_class[_desc(node)] += 1
        return super().generic_visit(node, **kwargs)


def _digest(items: list[str]) -> str:
    return hashlib.sha256("\n".join(items).encode()).hexdigest()[:16]


def record_real_programs() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, prog in real_programs().items():
        rec: dict[str, Any] = {}
        pre = [_desc(v) for v in trees.pre_walk_values(prog)]
        rec["pre_values/len"] = len(pre)
        rec["pre_values/digest"] = _digest(pre)
        rec["pre_values/node_histogram"] = dict(
            sorted(collections.Counter(p for p in pre if p[0].isupper()).items())
        )
        post_i = [f"{k}:{_desc(v)}" for k, v in trees.post_walk_items(prog)]
        rec["post_items/len"] = len(post_i)
        rec["post_items/digest"] = _digest(post_i)
        pre_i = [f"{k}:{_desc(v)}" for k, v in trees.pre_walk_items(prog)]
        rec["pre_items/len"] = len(pre_i)
        rec["pre_items/digest"] = _digest(pre_i)
        rec["post_values/len"] = len(list(trees.post_walk_values(prog)))
        rec["bfs_values/len"] = len(list(trees.bfs_walk_values(prog)))
        rec["bfs_items"] = _try(lambda: len(list(trees.bfs_walk_items(prog))))
        v = _CountVisits()
        v.visit(prog)
        rec["NodeVisitor/visits_by_class"] = dict(sorted(v.by_class.items()))
        res = eve.NodeTranslator().visit(prog)
        rec["NodeTranslator/identity"] = {
            "equal": res == prog,
            "root_same_object": res is prog,
            "pre_values_len": len(list(trees.pre_walk_values(res))),
        }
        symtabs = [
            sorted(n.annex.symtable)
            for n in trees.pre_walk_values(prog)
            if isinstance(n, eve.Node) and "symtable" in getattr(n, "annex", None).__dict__
        ]
        symtabs_res = [
            sorted(n.annex.symtable)
            for n in trees.pre_walk_values(res)
            if isinstance(n, eve.Node) and "symtable" in getattr(n, "annex", None).__dict__
        ]
        rec["symtable/scopes"] = symtabs
        rec["symtable/preserved_by_rebuild"] = symtabs == symtabs_res
        out[name] = rec
    return out


# -- value trees --------------------------------------------------------------------------------


class NT(NamedTuple):
    x: int
    y: int


@dataclasses.dataclass(frozen=True)
class DC:
    x: Any
    y: Any


class _Opaque:
    pass


def record_flatten_equalize() -> dict[str, Any]:
    out: dict[str, Any] = {}
    flat = utils.flatten_nested_tuple
    for name, v in {
        "leaf": 1,
        "empty": (),
        "flat": (1, 2),
        "nested": (1, (2, (3, ())), 4),
        "list_inside_is_leaf": (1, [2, 3]),
        "namedtuple": NT(1, 2),
        "namedtuple_nested": (NT(1, 2), 3),
        "str": "ab",
        "none": None,
        "tuple_of_none": (None, (None,)),
    }.items():
        res = _try(lambda: flat(v))
        out[f"flatten_nested_tuple/{name}"] = (
            res if "raises" in res and isinstance(res, dict) else repr(res)
        )
    eq = utils.equalize_tuple_structure
    for name, (a, b, kw) in {
        "scalars": (1, 2, {}),
        "promote_first": (1, (2, 3), {}),
        "promote_second": ((1, 2), 3, {}),
        "pad": ((1,), (2, 3), {}),
        "nested": ((1, (2,)), ((3, 4), 5), {}),
        "not_bidirectional_promotion": (1, (2, 3), {"bidirectional": False}),
        "not_bidirectional_pad_first": ((1,), (2, 3), {"bidirectional": False}),
        "not_bidirectional_pad_second": ((1, 2), (3,), {"bidirectional": False}),
        "list_is_not_tuple": ([1], (2,), {}),
    }.items():
        res = _try(lambda: eq(a, b, fill_value="F", **kw))
        out[f"equalize_tuple_structure/{name}"] = res if isinstance(res, dict) else repr(res)
    return out


def _numpy_leaf_identity() -> list[bool]:
    a, b = np.arange(3), np.ones(2)
    res = utils.tree_map(lambda x: x)((a, (b,)))
    return [res[0] is a, res[1][0] is b]


def record_tree_map() -> dict[str, Any]:
    out: dict[str, Any] = {}
    tm = utils.tree_map
    add1 = tm(lambda x: x + 1)
    cases: dict[str, Callable[[], Any]] = {
        "leaf": lambda: add1(1),
        "nested": lambda: add1(((1, 2), 3)),
        "empty_tuple": lambda: add1(()),
        "namedtuple_becomes_plain_tuple": lambda: add1(NT(1, 2)),
        "list_inside_tuple_is_leaf": lambda: tm(lambda x: repr(x))((1, [2, 3])),
        "none_leaf": lambda: tm(lambda x: repr(x))((None, 1)),
        "two_args": lambda: tm(lambda x, y: x + y)(((1, 2), 3), ((4, 5), 6)),
        "first_arg_decides_leaf_vs_tuple": lambda: tm(lambda x, y: (x, y))(1, (2, 3)),
        "first_tuple_second_leaf": lambda: tm(lambda x, y: (x, y))((1, 2), 3),
        "length_mismatch": lambda: tm(lambda x, y: x + y)((1, 2), (10,)),
        "structure_mismatch": lambda: tm(lambda x, y: x + y)((1, (2, 3)), (10, 20)),
        "collection_type_list": lambda: tm(collection_type=list)(lambda x: x + 1)([[1, 2], 3]),
        "collection_type_list_ignores_tuple": lambda: tm(collection_type=list)(lambda x: repr(x))(
            [(1, 2), 3]
        ),
        "collection_type_tuple_of_types_requires_ctor": lambda: tm(collection_type=(list, tuple))(
            lambda x: x
        ),
        "collection_type_tuple_of_types": lambda: tm(
            collection_type=(list, tuple),
            result_collection_constructor=lambda v, elts: (
                tuple(elts) if isinstance(v, list) else list(elts)
            ),
        )(lambda x: x + 1)([(1, 2), 3]),
        "with_path_arg": lambda: tm(with_path_arg=True)(lambda x, path: (x, path))(((1, 2), 3)),
        "with_path_arg_leaf_root": lambda: tm(with_path_arg=True)(lambda x, path: (x, path))(5),
        "unpack": lambda: tm(unpack=True)(lambda x: (x, x * x))(((2, 3), 4)),
        "unpack_ragged_result": lambda: tm(unpack=True)(lambda x: (x,) if x == 2 else (x, x))(
            (2, 3)
        ),
        "unpack_leaf_root": lambda: tm(unpack=True)(lambda x: (x, x))(1),
        "numpy_leaf_identity": _numpy_leaf_identity,
        "decorator_form": lambda: tm(lambda x: x * 2)(((1,), 2)),
    }
    for name, fn in cases.items():
        res = _try(fn)
        out[f"tree_map/{name}"] = res if isinstance(res, dict) and "raises" in res else repr(res)

    # eve node leaf, plain
    class N(eve.Node):
        v: int = 0

    out["tree_map/eve_node_is_leaf_real"] = repr(tm(lambda x: type(x).__name__)((N(), (N(),))))
    # the shape checks are `assert`s: behavior under `python -O`
    snippet = textwrap.dedent(
        """
        from gt4py.next import utils
        r = []
        for args in [((1, 2), (10,)), ((1, 2), (10, 20, 30))]:
            try:
                r.append(repr(utils.tree_map(lambda x, y: x + y)(*args)))
            except BaseException as e:
                r.append(type(e).__name__)
        try:
            r.append(repr(utils.tree_map(lambda x, y: x + y)((1, 2), (10, (20,)))))
        except BaseException as e:
            r.append(type(e).__name__)
        print("|".join(r))
        """
    )
    for flag, label in ((None, "normal"), ("-O", "optimized")):
        cmd = [sys.executable] + ([flag] if flag else []) + ["-c", snippet]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        out[f"tree_map/shape_checks/{label}"] = proc.stdout.strip() or proc.stderr.strip()[-200:]
    return out


def record_type_trees() -> dict[str, Any]:
    out: dict[str, Any] = {}
    i64 = ts.ScalarType(kind=ts.ScalarKind.INT64)
    f64 = ts.ScalarType(kind=ts.ScalarKind.FLOAT64)
    fld = ts.FieldType(dims=[IDim], dtype=f64)
    tup = ts.TupleType(types=[i64, ts.TupleType(types=[fld, f64])])
    out["primitive_constituents"] = [repr(t) for t in type_info.primitive_constituents(tup)]
    out["primitive_constituents/paths"] = [
        (repr(t), p) for t, p in type_info.primitive_constituents(tup, with_path_arg=True)
    ]
    out["primitive_constituents/leaf"] = [repr(t) for t in type_info.primitive_constituents(i64)]
    out["tree_map_type/identity_equal"] = type_info.tree_map_type(lambda t: t)(tup) == tup
    out["tree_map_type/identity_same_object"] = type_info.tree_map_type(lambda t: t)(tup) is tup
    out["tree_map_type/leaf_objects_shared"] = (
        type_info.tree_map_type(lambda t: t)(tup).types[0] is tup.types[0]
    )
    out["tree_map_type/result_type"] = type(type_info.tree_map_type(lambda t: t)(tup)).__name__
    out["tree_map_type/to_float"] = repr(type_info.tree_map_type(lambda t: f64)(tup))
    # the `types` list of a rebuilt tuple type is a new list; leaves are shared
    rebuilt = type_info.tree_map_type(lambda t: t)(tup)
    out["tree_map_type/types_list_new"] = rebuilt.types is not tup.types
    out["tree_map_type/types_list_is_list"] = type(rebuilt.types).__name__
    return out


def record_named_collections() -> dict[str, Any]:
    out: dict[str, Any] = {}
    tmn = named_collections.tree_map_named_collection

    @tmn
    def add(x: Any, y: Any) -> Any:
        return x + y

    for name, (a, b) in {
        "dataclass": (DC(1, 2), DC(10, 20)),
        "namedtuple": (NT(1, 2), NT(10, 20)),
        "plain_tuple": ((1, 2), (10, 20)),
        "leaf": (1, 2),
        "namedtuple_in_tuple": ((NT(1, 2), 3), (NT(10, 20), 4)),
        "dataclass_in_dataclass": (DC(DC(1, 2), 3), DC(DC(10, 20), 4)),
        "namedtuple_in_namedtuple": (NT(1, 2), NT(10, 20)),
    }.items():
        res = _try(lambda: add(a, b))
        out[f"tree_map_named_collection/{name}"] = (
            res if isinstance(res, dict) else [type(res).__name__, repr(res)]
        )
    # mismatched structure between inputs is not checked (source TODO)
    out["tree_map_named_collection/mismatch_dataclass_vs_tuple"] = _try(
        lambda: repr(add(DC(1, 2), (10, 20)))
    )
    return out


def normalize(data: Any) -> Any:
    return json.loads(json.dumps(data, sort_keys=True))


def record_all() -> dict[str, Any]:
    return normalize(
        {
            "real_programs": record_real_programs(),
            "flatten_equalize": record_flatten_equalize(),
            "tree_map": record_tree_map(),
            "type_trees": record_type_trees(),
            "named_collections": record_named_collections(),
        }
    )


if __name__ == "__main__":
    json.dump(record_all(), open(sys.argv[1], "w"), indent=1, sort_keys=True)
    print("wrote", sys.argv[1])
