# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Corpus and recorders for the tree-handling contract tests (EXP-01).

The recorders turn the observable behavior of the eve walks, `NodeVisitor` and `NodeTranslator`
on a fixed corpus of trees into plain JSON-able data. `test_tree_contracts.py` freezes that data
(`tree_contracts_golden.json`) so that any change in behavior shows up as a diff.
Run this module as a script to (re)generate the data: `python tree_contracts_corpus.py out.json`.
"""

from __future__ import annotations

import collections
import enum
import itertools
import json
import sys
from typing import Any, Callable, Optional

from gt4py import eve
from gt4py.eve import trees


class Color(enum.Enum):
    RED = 1


class Gen(eve.Node):
    lst: list[Any]
    mp: dict[str, Any]
    st: set[Any]
    tup: tuple[Any, ...]
    s: str
    b: bytes
    n: Optional[Any] = None
    child: Optional[Any] = None


class GenChild(Gen):
    pass


class Box(eve.Node):
    value: Any = None


class Opaque:
    """A plain object that is neither a Node nor registered as tree-like."""

    def __init__(self, tag: str):
        self.tag = tag

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Opaque) and other.tag == self.tag

    def __hash__(self) -> int:
        return hash(self.tag)

    def __repr__(self) -> str:
        return f"Opaque({self.tag!r})"


def _gen(**kw: Any) -> Gen:
    base: dict[str, Any] = dict(lst=[], mp={}, st=set(), tup=(), s="", b=b"")
    base.update(kw)
    return Gen(**base)


def build_trees() -> dict[str, Any]:
    shared_list = [1, 2]
    shared_node = Box(value=7)
    return {
        "empty": _gen(),
        "scalars": _gen(s="abc", b=b"xy", n=None),
        "containers": _gen(
            lst=[1, [2, 3], "s"], mp={"a": 1, "b": [4]}, st={5, 6}, tup=(7, (8, 9)), s="x"
        ),
        "none_inside": _gen(lst=[None, 1], mp={"k": None}, n=None),
        "nested": _gen(lst=[Box(value=1), Box(value=[2])], child=_gen(s="inner", lst=[3])),
        "aliased": _gen(lst=shared_list, mp={"x": shared_list}, tup=(shared_node, shared_node)),
        "enum_and_opaque": _gen(lst=[Color.RED, Opaque("o")], tup=(Opaque("p"),)),
        "subclass": GenChild(lst=[1], mp={}, st=set(), tup=(), s="sub", b=b""),
    }


# -- value descriptions -------------------------------------------------------------------------


def describe(v: Any) -> str:
    """Short, deterministic, JSON-friendly description of a tree element."""
    if isinstance(v, eve.Node):
        return type(v).__name__
    if isinstance(v, (list, tuple, set, frozenset, dict)):
        n = len(v)
        return f"{type(v).__name__}[{n}]"
    if v is None or isinstance(v, (bool, int, float, str, bytes, enum.Enum)):
        return repr(v)
    return f"<{type(v).__name__}>"


def _try(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except BaseException as e:  # noqa: BLE001 - recording exceptions is the point
        return {"raises": type(e).__name__}


# -- walks --------------------------------------------------------------------------------------

WALKS = {
    "pre_values": trees.pre_walk_values,
    "post_values": trees.post_walk_values,
    "bfs_values": trees.bfs_walk_values,
    "pre_items": trees.pre_walk_items,
    "post_items": trees.post_walk_items,
    "bfs_items": trees.bfs_walk_items,
}


def _walk_record(walk: Callable[[Any], Any], root: Any) -> Any:
    def run() -> Any:
        res = walk(root)
        out = []
        for item in res:
            if isinstance(item, tuple) and len(item) == 2 and walk.__name__.endswith("items"):
                k, v = item
                out.append(f"{k!r}:{describe(v)}")
            else:
                out.append(describe(item))
        return out

    return _try(run)


def record_walks() -> dict[str, Any]:
    result: dict[str, Any] = {}
    for tname, tree in build_trees().items():
        for wname, walk in WALKS.items():
            result[f"{tname}/{wname}"] = _walk_record(walk, tree)
    # non-node roots
    roots = {
        "list_root": [1, [2, 3]],
        "tuple_root": (1, (2,)),
        "dict_root": {"a": [1], "b": 2},
        "set_root": {1, 2},
        "str_root": "abc",
        "bytes_root": b"ab",
        "int_root": 3,
        "none_root": None,
        "opaque_root": Opaque("r"),
    }
    for rname, root in roots.items():
        for wname, walk in WALKS.items():
            result[f"{rname}/{wname}"] = _walk_record(walk, root)
    return result


def record_walk_misc() -> dict[str, Any]:
    out: dict[str, Any] = {}
    tree = build_trees()["containers"]
    # return types of the public entry points
    out["pre_values_type"] = type(trees.pre_walk_values(tree)).__name__
    out["walk_values_default_order"] = [describe(v) for v in trees.walk_values(tree)] == [
        describe(v) for v in trees.pre_walk_values(tree)
    ]
    for order in trees.TraversalOrder:
        out[f"walk_values/{order.name}/len"] = len(list(trees.walk_values(tree, order)))
        out[f"walk_items/{order.name}/len"] = len(list(trees.walk_items(tree, order)))
    out["walk_values_invalid_order"] = _try(lambda: list(trees.walk_values(tree, "dfs")))  # type: ignore[arg-type]
    out["node_method_walk_values_len"] = len(tree.walk_values().to_list())
    # XIterable composition on walks
    out["pre_values_if_int"] = trees.pre_walk_values(tree).if_isinstance(int).to_list()
    # one-shot
    it = trees.pre_walk_values(tree)
    first = len(list(it))
    out["one_shot"] = [first, len(list(it))]
    # laziness: pulling one item must not require pulling the children of siblings
    pulled: list[str] = []

    class Spy:
        def __init__(self, tag: str, kids: list[Any]):
            self.tag, self.kids = tag, kids

        def children(self) -> Any:
            pulled.append(self.tag)
            return iter(self.kids)

    trees.register_tree_like(
        Spy,
        iter_values_fn=lambda s: s.children(),
        iter_items_fn=lambda s: enumerate(s.children()),
    )
    spy_tree = Spy("r", [Spy("a", [Spy("a1", [])]), Spy("b", [])])
    for wname in (
        "pre_values",
        "post_values",
        "bfs_values",
        "pre_items",
        "post_items",
        "bfs_items",
    ):
        pulled.clear()
        res = WALKS[wname](spy_tree)
        _ = next(iter(res))
        out[f"lazy_first_item/{wname}/children_pulled"] = list(pulled)
    # tree-like registration seen by walks: Spy has no iter_children_values method, so the
    # `*_values` walks that do not dispatch cannot see its children
    for wname in ("pre_values", "post_values", "bfs_values"):
        out[f"spy_values_len/{wname}"] = len(list(WALKS[wname](Spy("r", [Spy("a", [])]))))

    # an object whose `iter_children_values` attribute is `None`
    class NoChildren:
        iter_children_values = None

    for wname in ("pre_values", "post_values", "bfs_values"):
        out[f"none_children_attr/{wname}"] = _walk_record(WALKS[wname], NoChildren())
    return out


# -- deep / wide trees (limits) -----------------------------------------------------------------


class Chain(eve.Node):
    nxt: Optional[Chain] = None


Chain.update_forward_refs()


class Fan(eve.Node):
    kids: list[int]


def record_limits() -> dict[str, Any]:
    out: dict[str, Any] = {}
    depth = 5 * sys.getrecursionlimit()
    chain = Chain()
    for _ in range(depth - 1):
        chain = Chain(nxt=chain)
    out["depth_over_5x_recursion_limit"] = True
    for wname, walk in WALKS.items():
        out[f"chain/{wname}"] = _try(lambda: len(list(walk(chain))))

    class V(eve.NodeVisitor):
        pass

    out["chain/NodeVisitor"] = _try(lambda: V().visit(chain))
    out["chain/NodeTranslator"] = _try(lambda: eve.NodeTranslator().visit(chain))
    # BFS over a wide, shallow node: recursion depth of the current BFS grows with node count
    for n in (100, 400, 2000):
        fan = Fan(kids=list(range(n)))
        out[f"fan{n}/bfs_items"] = _try(lambda: len(list(trees.bfs_walk_items(fan))))
        out[f"fan{n}/bfs_values"] = _try(lambda: len(list(trees.bfs_walk_values(fan))))
        out[f"fan{n}/pre_values"] = _try(lambda: len(list(trees.pre_walk_values(fan))))
    return out


# -- NodeVisitor --------------------------------------------------------------------------------


class _Rec:
    def __init__(self) -> None:
        self.log: list[str] = []


class GenericOnly(_Rec, eve.NodeVisitor):
    def generic_visit(self, node: Any, **kwargs: Any) -> Any:
        self.log.append(describe(node))
        return super().generic_visit(node, **kwargs)


class WithLeafMethods(GenericOnly):
    def visit_int(self, node: int, **kwargs: Any) -> None:
        self.log.append(f"visit_int:{node}")

    def visit_str(self, node: str, **kwargs: Any) -> None:
        self.log.append(f"visit_str:{node!r}")

    def visit_NoneType(self, node: None, **kwargs: Any) -> None:
        self.log.append("visit_NoneType")

    def visit_list(self, node: list, **kwargs: Any) -> None:
        self.log.append(f"visit_list[{len(node)}]")
        self.generic_visit(node, **kwargs)


class WithNodeFallback(GenericOnly):
    def visit_Node(self, node: eve.Node, **kwargs: Any) -> None:
        self.log.append(f"visit_Node:{type(node).__name__}")
        self.generic_visit(node, **kwargs)


class WithBaseNames(GenericOnly):
    def visit_Gen(self, node: Gen, **kwargs: Any) -> None:
        self.log.append(f"visit_Gen:{type(node).__name__}")
        self.generic_visit(node, **kwargs)


class KwargsVisitor(GenericOnly):
    def visit_Box(self, node: Box, *, depth: int = 0, **kwargs: Any) -> None:
        self.log.append(f"Box@{depth}")
        self.generic_visit(node, depth=depth + 1, **kwargs)

    def visit_Gen(self, node: Gen, *, depth: int = 0, **kwargs: Any) -> None:
        self.log.append(f"Gen@{depth}")
        self.generic_visit(node, depth=depth + 1, **kwargs)

    def visit_int(self, node: int, *, depth: int = 0, **kwargs: Any) -> None:
        self.log.append(f"int{node}@{depth}")


class ReturnsValue(eve.NodeVisitor):
    def visit_Box(self, node: Box, **kwargs: Any) -> Any:
        return ("box", node.value)


def fresh(vcls: Any) -> Any:
    """Reset the class-level dispatch cache so recordings do not depend on test order."""
    vcls._node_visitor_cache_ = {}
    return vcls()


def record_visitor() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for tname, tree in build_trees().items():
        for vcls in (GenericOnly, WithLeafMethods, WithNodeFallback, WithBaseNames):
            v = fresh(vcls)
            res = _try(lambda: v.visit(tree))
            out[f"{vcls.__name__}/{tname}"] = {"log": v.log, "result": res}
    # kwargs propagation
    v = fresh(KwargsVisitor)
    v.visit(build_trees()["nested"])
    out["KwargsVisitor/nested"] = v.log
    # dispatch of immutable leaves without a visit method: the FIRST occurrence of each leaf
    # class still reaches `generic_visit` (it is what populates the class-level cache), later
    # occurrences are skipped. A `generic_visit` override therefore observes leaves only once.
    v = fresh(GenericOnly)
    tree = build_trees()["containers"]
    v.visit(tree)
    cold = list(v.log)
    v.log.clear()
    v.visit(tree)
    out["leaf_dispatch/cold_cache_log"] = cold
    out["leaf_dispatch/warm_cache_log"] = list(v.log)
    # return values are not forwarded by generic_visit
    out["ReturnsValue/box_direct"] = ReturnsValue().visit(Box(value=3))
    out["ReturnsValue/nested_in_gen"] = ReturnsValue().visit(_gen(child=Box(value=3)))
    # dispatch cache content after a run
    v = fresh(WithLeafMethods)
    v.visit(build_trees()["containers"])
    out["cache_after_run"] = {
        k.__name__: n
        for k, n in sorted(
            WithLeafMethods._node_visitor_cache_.items(), key=lambda kv: kv[0].__name__
        )
    }
    # visiting non-node roots
    for rname, root in {
        "list": [1, [2]],
        "dict": {"a": 1},
        "set": {1},
        "str": "abc",
        "int": 4,
        "none": None,
        "opaque": Opaque("o"),
    }.items():
        v = fresh(WithLeafMethods)
        out[f"WithLeafMethods/root_{rname}"] = {"result": _try(lambda: v.visit(root)), "log": v.log}
    # visiting a dict visits values, never keys
    v = fresh(WithLeafMethods)
    v.visit({"key": 1})
    out["dict_keys_not_visited"] = v.log
    return out


# -- NodeTranslator -----------------------------------------------------------------------------


class Identity(eve.NodeTranslator):
    pass


class PlusOne(eve.NodeTranslator):
    def visit_int(self, node: int, **kwargs: Any) -> int:
        return node + 1


class DropInts(eve.NodeTranslator):
    def visit_int(self, node: int, **kwargs: Any) -> Any:
        return eve.NOTHING if node % 2 else node


class DropNone(eve.NodeTranslator):
    def visit_NoneType(self, node: None, **kwargs: Any) -> Any:
        return eve.NOTHING


class DropStr(eve.NodeTranslator):
    def visit_str(self, node: str, **kwargs: Any) -> Any:
        return eve.NOTHING


class DropBoxes(eve.NodeTranslator):
    def visit_Box(self, node: Box, **kwargs: Any) -> Any:
        return eve.NOTHING


class KeepAnnex(eve.NodeTranslator):
    PRESERVED_ANNEX_ATTRS = ("keep",)


class KwargsTranslator(eve.NodeTranslator):
    def visit_Box(self, node: Box, *, depth: int = 0, **kwargs: Any) -> Any:
        new = self.generic_visit(node, depth=depth + 1, **kwargs)
        return new

    def visit_int(self, node: int, *, depth: int = 0, **kwargs: Any) -> int:
        return depth * 100 + node


def _shape(x: Any) -> Any:
    """Structural projection of a rebuilt value, capturing concrete types."""
    if isinstance(x, eve.Node):
        return [type(x).__name__, {k: _shape(v) for k, v in x.iter_children_items()}]
    if isinstance(x, dict):
        return [type(x).__name__, {str(k): _shape(v) for k, v in x.items()}]
    if isinstance(x, (list, tuple, set, frozenset)):
        items = [_shape(v) for v in x]
        if isinstance(x, (set, frozenset)):
            items = sorted(items, key=repr)
        return [type(x).__name__, items]
    return repr(x)


def _identity_report(src: Any, dst: Any) -> dict[str, Any]:
    """Which parts of `dst` are the very same objects as in `src` (by position)."""
    rep: dict[str, Any] = {"root_is_same": src is dst, "equal": src == dst}
    if isinstance(src, eve.Node) and isinstance(dst, eve.Node):
        same = {}
        for (k, a), (_, b) in zip(src.iter_children_items(), dst.iter_children_items()):
            same[k] = a is b
        rep["fields_same_object"] = same
    return rep


def record_translator() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for tname, tree in build_trees().items():
        res = _try(lambda: Identity().visit(tree))
        if isinstance(res, dict):
            out[f"Identity/{tname}"] = res
            continue
        out[f"Identity/{tname}"] = {
            "shape": _shape(res),
            **_identity_report(tree, res),
        }
    # alias handling: the two `shared_list` occurrences / the two `shared_node` occurrences
    aliased = build_trees()["aliased"]
    res = Identity().visit(aliased)
    out["Identity/aliased/alias_preserved"] = {
        "list_alias_in_source": aliased.lst is aliased.mp["x"],
        "list_alias_in_result": res.lst is res.mp["x"],
        "node_alias_in_source": aliased.tup[0] is aliased.tup[1],
        "node_alias_in_result": res.tup[0] is res.tup[1],
    }
    # leaves
    res = Identity().visit(build_trees()["scalars"])
    src = build_trees()["scalars"]
    out["Identity/leaf_sharing"] = {
        "str_same_object": res.s is src.s or res.s == src.s,
        "bytes_equal": res.b == src.b,
    }
    # opaque objects are deep-copied: equal but not the same object
    src = build_trees()["enum_and_opaque"]
    res = Identity().visit(src)
    out["Identity/opaque_deepcopied"] = {
        "opaque_same_object": res.lst[1] is src.lst[1],
        "opaque_equal": res.lst[1] == src.lst[1],
        "enum_same_object": res.lst[0] is src.lst[0],
    }
    for name, tr in {
        "PlusOne": PlusOne,
        "DropInts": DropInts,
        "DropNone": DropNone,
        "DropStr": DropStr,
        "DropBoxes": DropBoxes,
    }.items():
        for tname in ("containers", "none_inside", "nested", "scalars"):
            res = _try(lambda: tr().visit(build_trees()[tname]))
            out[f"{name}/{tname}"] = res if isinstance(res, dict) else _shape(res)
    # kwargs
    out["KwargsTranslator/nested"] = _shape(KwargsTranslator().visit(build_trees()["nested"]))
    # annex
    src = build_trees()["nested"]
    src.annex.keep = "K"
    src.annex.drop = "D"
    src.child.annex.keep = "Kc"
    for tr in (Identity, KeepAnnex):
        res = tr().visit(src)
        out[f"annex/{tr.__name__}"] = {
            "root": sorted(res.annex.__dict__.keys()) if hasattr(res, "__node_annex__") else None,
            "child": sorted(res.child.annex.__dict__.keys())
            if hasattr(res.child, "__node_annex__")
            else None,
        }
    # containers that the rebuild cannot handle
    Named = collections.namedtuple("Named", "a b")
    odd = {
        "namedtuple": Named(1, 2),
        "defaultdict": collections.defaultdict(list, {"a": 1}),
        "ordereddict": collections.OrderedDict(a=1),
        "frozenset": frozenset({1, 2}),
        "tuple": (1, (2, 3)),
        "bytearray": bytearray(b"ab"),
        "range": range(3),
    }
    for oname, obj in odd.items():
        res = _try(lambda: Identity().visit(obj))
        out[f"Identity/odd/{oname}"] = (
            res if isinstance(res, dict) and "raises" in res else _shape(res)
        )

    # a user-registered tree-like type is traversed by visitors but deep-copied by translators
    class Mine:
        def __init__(self, items: list[Any]):
            self.items = items

    trees.register_tree_like(
        Mine, iter_values_fn=lambda m: iter(m.items), iter_items_fn=lambda m: enumerate(m.items)
    )
    pl = PlusOne().visit(Mine([1, 2]))
    out["PlusOne/custom_tree_like"] = {
        "type": type(pl).__name__,
        "items": pl.items if isinstance(pl, Mine) else None,
    }
    wl = fresh(WithLeafMethods)
    wl.visit(Mine([1, 2]))
    out["WithLeafMethods/custom_tree_like"] = wl.log

    # IMMUTABLE_LEAF_TYPES extension point
    class Frozen:
        pass

    class SharesFrozen(eve.NodeTranslator):
        IMMUTABLE_LEAF_TYPES = (*eve.NodeTranslator.IMMUTABLE_LEAF_TYPES, Frozen)

    f = Frozen()
    out["IMMUTABLE_LEAF_TYPES"] = {
        "default_copies": Identity().visit(Box(value=f)).value is not f,
        "extended_shares": SharesFrozen().visit(Box(value=f)).value is f,
        "default_names": [t.__name__ for t in eve.NodeTranslator.IMMUTABLE_LEAF_TYPES],
    }
    # `Node.copy` contrast: deepcopy, aliases/cycles preserved through one memo
    src = build_trees()["aliased"]
    cp = src.copy({})
    out["Node.copy"] = {
        "list_alias_preserved": cp.lst is cp.mp["x"],
        "node_alias_preserved": cp.tup[0] is cp.tup[1],
        "equal": cp == src,
        "fields_same_object": cp.lst is src.lst,
    }
    return out


def normalize(data: Any) -> Any:
    return json.loads(json.dumps(data, sort_keys=True))


def record_all() -> dict[str, Any]:
    return normalize(
        {
            "walks": record_walks(),
            "walk_misc": record_walk_misc(),
            "limits": record_limits(),
            "visitor": record_visitor(),
            "translator": record_translator(),
        }
    )


if __name__ == "__main__":
    json.dump(record_all(), open(sys.argv[1], "w"), indent=1, sort_keys=True)
    print("wrote", sys.argv[1])
