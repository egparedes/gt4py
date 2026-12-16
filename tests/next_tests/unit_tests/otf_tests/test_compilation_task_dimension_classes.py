# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""
Compilation tasks over dimensions that a worker cannot import.

The `ProcessRunner` compiles in a spawn worker, which cannot import classes declared in an
interactive `__main__` (a notebook). A compilation task therefore holds no dimension class: the
IR, the argument types and the offset provider hold dimension specs, which pickle by value.
"""

import io
import os
import pickle
import subprocess
import sys
import types
import warnings

import numpy as np
import pytest

import gt4py.next as gtx
from gt4py._core import definitions as core_defs
from gt4py.next import common, fingerprinting
from gt4py.next.ffront.fbuiltins import neighbor_sum
from gt4py.next.iterator import ir as itir
from gt4py.next.otf import arguments, compilation_tasks, runners
from gt4py.next.type_system import type_specifications as ts


def _notebook_dim(name: str, base: type, **kwargs) -> type[gtx.Dimension]:
    # As if declared in a notebook cell: module `__main__`, which a spawn worker cannot import.
    return types.new_class(
        name,
        (base,),
        kwargs,
        lambda namespace: namespace.update(__module__="__main__", __qualname__=name),
    )


NbIDim = _notebook_dim("NbIDim", gtx.CartesianDimension)
NbKHalfDim = _notebook_dim(
    "NbKHalfDim", gtx.CartesianAxisEdge["NbKDim"], kind=gtx.DimensionKind.VERTICAL
)
NbKDim = _notebook_dim(
    "NbKDim", gtx.CartesianAxisPoint[NbKHalfDim], kind=gtx.DimensionKind.VERTICAL
)
NbVertex = _notebook_dim("NbVertex", gtx.Dimension)
NbEdge = _notebook_dim("NbEdge", gtx.Dimension)
NbV2EDim = _notebook_dim("NbV2EDim", gtx.Dimension, kind=gtx.DimensionKind.LOCAL)
_NOTEBOOK_DIMS = (NbIDim, NbKHalfDim, NbKDim, NbVertex, NbEdge, NbV2EDim)

NbV2E = gtx.FieldOffset(NbV2EDim.tag, source=NbEdge, target=(NbVertex, NbV2EDim))


@gtx.field_operator
def _cartesian_shift(
    a: gtx.Field[gtx.Dims[NbIDim, NbKDim], gtx.float64],
) -> gtx.Field[gtx.Dims[NbIDim, NbKDim], gtx.float64]:
    return a(NbIDim + 1) + a(NbKHalfDim + 0.5)(NbKDim - 0.5)


@gtx.program
def cartesian_program(
    a: gtx.Field[gtx.Dims[NbIDim, NbKDim], gtx.float64],
    out: gtx.Field[gtx.Dims[NbIDim, NbKDim], gtx.float64],
):
    # a static domain, keyed by dimension classes
    _cartesian_shift(a, out=out, domain={NbIDim: (0, 4), NbKDim: (0, 3)})


@gtx.field_operator
def _neighbor_sum(
    e: gtx.Field[gtx.Dims[NbEdge], gtx.float64],
) -> gtx.Field[gtx.Dims[NbVertex], gtx.float64]:
    return neighbor_sum(e(NbV2E), axis=NbV2EDim)


@gtx.program
def unstructured_program(
    e: gtx.Field[gtx.Dims[NbEdge], gtx.float64],
    out: gtx.Field[gtx.Dims[NbVertex], gtx.float64],
):
    _neighbor_sum(e, out=out, domain={NbVertex: (0, 2)})


@pytest.fixture
def interactive_main(monkeypatch):
    main = types.ModuleType("__main__")  # no `__file__`: a notebook / REPL `__main__`
    for dim in _NOTEBOOK_DIMS:
        setattr(main, dim.__qualname__, dim)
    monkeypatch.setitem(sys.modules, "__main__", main)
    return main


def _dimension_classes_in(obj: object) -> list[type[gtx.Dimension]]:
    """The dimension classes that pickling `obj` meets, at any depth."""
    found: list[type[gtx.Dimension]] = []

    class _Pickler(pickle.Pickler):
        def reducer_override(self, obj: object) -> object:
            # called for every object pickled, classes included
            if isinstance(obj, common.DimensionMeta):
                found.append(obj)
            return NotImplemented

    _Pickler(io.BytesIO()).dump(obj)
    return found


def _names_loaded_from_main(obj: object) -> list[str]:
    """The names that unpickling `obj` looks up in `__main__`, which a spawn worker cannot."""
    found: list[str] = []

    class _Unpickler(pickle.Unpickler):
        def find_class(self, module: str, name: str):
            if module == "__main__":
                found.append(name)
            return super().find_class(module, name)

    _Unpickler(io.BytesIO(pickle.dumps(obj))).load()
    return found


def _dimension_classes_fingerprinted(obj: object) -> list[type[gtx.Dimension]]:
    """The dimension classes that fingerprinting `obj` meets, at any depth."""
    found: list[type[gtx.Dimension]] = []

    def deconstructor(obj: object) -> fingerprinting.Deconstruction:
        if isinstance(obj, common.DimensionMeta):
            found.append(obj)
        return fingerprinting.strict_fingerprint_deconstructor(obj)

    fingerprinting.catabolize(
        obj,
        deconstructor=deconstructor,
        aggregator=fingerprinting.fingerprint_aggregator,
        allow_cycles=True,
    )
    return found


def _ir_dimensions(program: itir.Program) -> set[common.DimensionSpec]:
    return program.walk_values().if_isinstance(itir.AxisLiteral).getattr("dim").to_set()


def _cartesian_task(offset_provider=None):
    a = gtx.zeros({NbIDim: 6, NbKDim: 4})
    return compilation_tasks.make_compilation_task(
        gtx.gtfn_cpu,
        cartesian_program.definition_stage,
        arguments.CompileTimeArgs.from_concrete(a, a, offset_provider=offset_provider or {}),
    )


def _cartesian_task_with_a_dimension_in_the_offset_provider():
    # what a `FieldOffset("Ioff", source=NbIDim, target=(NbIDim,))` is given in the embedded
    # backends; gtfn compiles no such offset provider, so the task is not compiled
    return _cartesian_task(offset_provider={"Ioff": NbIDim})


def _unstructured_task():
    e = gtx.zeros({NbEdge: 3})
    v = gtx.zeros({NbVertex: 2})
    v2e = gtx.as_connectivity(
        domain={NbVertex: 2, NbV2EDim: 2},
        codomain=NbEdge,
        data=np.array([[0, 1], [1, 2]], np.int32),
    )
    return compilation_tasks.make_compilation_task(
        gtx.gtfn_cpu,
        unstructured_program.definition_stage,
        arguments.CompileTimeArgs.from_concrete(e, v, offset_provider={NbV2EDim.tag: v2e}),
    )


def _neighbor_connectivity_type():
    # built by hand from classes, as for compiling ahead of time
    connectivity_type = common.NeighborConnectivityType(
        domain=(NbVertex, NbV2EDim),
        codomain=NbEdge,
        skip_value=None,
        dtype=core_defs.Int32DType(),
        max_neighbors=2,
    )
    assert connectivity_type.codomain == NbEdge.spec
    assert connectivity_type.domain == (NbVertex.spec, NbV2EDim.spec)
    return connectivity_type


def _connectivity_type():
    connectivity_type = common.ConnectivityType(
        domain=[NbVertex], codomain=NbEdge, skip_value=None, dtype=core_defs.Int32DType()
    )
    assert (connectivity_type.domain, connectivity_type.codomain) == ((NbVertex.spec,), NbEdge.spec)
    return connectivity_type


def _unstructured_task_with_an_offset_provider_type():
    # The offset provider type is lowered like an offset provider; compiling a program with it
    # fails later, in the code generation of the backends, which need the tables.
    def field_type(dim: type[gtx.Dimension]) -> ts.FieldType:
        return ts.FieldType(dims=[dim.spec], dtype=ts.ScalarType(ts.ScalarKind.FLOAT64))

    return compilation_tasks.make_compilation_task(
        gtx.gtfn_cpu,
        unstructured_program.definition_stage,
        arguments.CompileTimeArgs(
            args=(field_type(NbEdge), field_type(NbVertex)),
            kwargs={},
            offset_provider={NbV2EDim.tag: _neighbor_connectivity_type()},
            argument_descriptor_contexts={},
        ),
    )


def test_the_walker_finds_a_dimension_class(interactive_main):
    assert _dimension_classes_in({"nested": [(NbIDim.spec, NbKDim)]}) == [NbKDim]
    assert _dimension_classes_fingerprinted({"nested": [(NbIDim.spec, NbKDim)]}) == [NbKDim]


@pytest.mark.parametrize(
    "make_task, dims",
    [
        (_cartesian_task, {NbIDim, NbKDim, NbKHalfDim}),
        (_cartesian_task_with_a_dimension_in_the_offset_provider, {NbIDim, NbKDim, NbKHalfDim}),
        (_unstructured_task, {NbVertex}),
        (_unstructured_task_with_an_offset_provider_type, {NbVertex}),
    ],
    ids=["cartesian", "cartesian_offset_provider", "unstructured", "unstructured_offset_type"],
)
def test_a_compilation_task_holds_no_dimension_class(interactive_main, make_task, dims):
    task = make_task()
    shipped = (task.executor, task.compilable)

    # the program is lowered over these dimensions, held as specs
    assert {dim.spec for dim in dims} <= _ir_dimensions(task.compilable.data)
    assert _dimension_classes_in(shipped) == []
    assert _names_loaded_from_main(shipped) == []


def _domain():
    domain = gtx.domain({NbIDim: (0, 4), NbKDim: (1, 3)})
    assert domain.dims == (NbIDim, NbKDim)  # the classes are now cached on the domain
    return domain


def _connectivity():
    connectivity = gtx.as_connectivity(
        domain={NbVertex: 2, NbV2EDim: 2},
        codomain=NbEdge,
        data=np.array([[0, 1], [1, 2]], np.int32),
    )
    assert connectivity.codomain is NbEdge
    return connectivity


def _cartesian_connectivity():
    connectivity = common.CartesianConnectivity.for_relocation(NbKDim, NbKHalfDim)
    assert (connectivity.domain_dim, connectivity.codomain) == (NbKHalfDim, NbKDim)
    return connectivity


@pytest.mark.parametrize(
    "make_obj",
    [
        _domain,
        lambda: common.Index(NbKHalfDim, 3),
        lambda: common.IndexRange(NbKDim, common.UnitRange(0, 3)),
        _connectivity,
        _cartesian_connectivity,
        lambda: NbV2E,
        _connectivity_type,
        _neighbor_connectivity_type,
    ],
    ids=[
        "domain",
        "index",
        "index_range",
        "connectivity",
        "cartesian_connectivity",
        "offset",
        "connectivity_type",
        "neighbor_connectivity_type",
    ],
)
def test_an_object_over_dimensions_pickles_and_fingerprints_only_specs(interactive_main, make_obj):
    obj = make_obj()

    assert _dimension_classes_in(obj) == []
    assert _names_loaded_from_main(obj) == []
    assert _dimension_classes_fingerprinted(obj) == []
    assert fingerprinting.strict_fingerprinter(pickle.loads(pickle.dumps(obj))) == (
        fingerprinting.strict_fingerprinter(obj)
    )


def test_the_compile_time_offset_provider_holds_specs():
    offset_provider = {"Ioff": NbIDim, "spec": NbKDim.spec}
    assert compilation_tasks.compile_time_offset_provider(offset_provider) == {
        "Ioff": NbIDim.spec,
        "spec": NbKDim.spec,
    }


def test_a_task_with_a_dimension_the_worker_cannot_import_compiles_in_a_spawn_worker(
    interactive_main, tmp_path
):
    """The real thing: a spawn worker, which cannot import `__main__`, unpickles and compiles."""
    task = _cartesian_task()
    runner = runners.ProcessRunner(max_workers=1, shared_session_cache_dir=str(tmp_path))
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message=".*in the calling thread.*")
            future = runner.submit(task)  # no fallback to the calling thread
        artifact = future.result(timeout=600)
    finally:
        runner.shutdown(wait=True)
    assert artifact is not None
    assert callable(gtx.gtfn_cpu.load_artifact(artifact))


_GUARDED_SCRIPT = """
import concurrent.futures
import multiprocessing
import warnings

import numpy as np

import gt4py.next as gtx
from gt4py.next import fingerprinting


class Vertex(gtx.Dimension): ...
class Edge(gtx.Dimension): ...
class E2VDim(gtx.Dimension, kind=gtx.DimensionKind.LOCAL): ...
class KHalfDim(gtx.CartesianAxisEdge["KDim"], kind=gtx.DimensionKind.VERTICAL): ...
class KDim(gtx.CartesianAxisPoint[KHalfDim], kind=gtx.DimensionKind.VERTICAL): ...


E2V = gtx.FieldOffset(E2VDim.tag, source=Vertex, target=(Edge, E2VDim))


@gtx.field_operator(backend=gtx.gtfn_cpu)
def first_vertex(v: gtx.Field[gtx.Dims[Vertex], gtx.float64]) -> gtx.Field[gtx.Dims[Edge], gtx.float64]:
    return v(E2V[0])


def describe():
    dims = (Vertex, E2VDim, KHalfDim)
    return [(d.spec, d.tag, fingerprinting.strict_fingerprinter(d)) for d in dims]


def identity(obj):
    return obj


if __name__ == "__main__":
    warnings.filterwarnings("error", message=".*in the calling thread.*")
    context = multiprocessing.get_context("spawn")
    with concurrent.futures.ProcessPoolExecutor(1, mp_context=context) as pool:
        assert pool.submit(describe).result() == describe()
        assert pool.submit(identity, KHalfDim).result() is KHalfDim

    e2v = gtx.as_connectivity([Edge, E2VDim], Vertex, np.array([[1, 0], [2, 1]], np.int32))
    out = gtx.zeros({Edge: 2})
    first_vertex(gtx.as_field([Vertex], np.arange(3.0)), out=out, offset_provider={E2VDim.tag: e2v})
    assert out.asnumpy().tolist() == [1.0, 2.0]
"""


def test_dimensions_declared_in_a_script_compile_in_a_spawn_worker(tmp_path):
    """
    A spawn worker re-imports a script's `__main__` as `__mp_main__`: its dimensions are the same.

    The worker declares the dimensions with the same specs and fingerprints, and a class it gets
    from the parent comes back as itself.
    """
    script = tmp_path / "script.py"
    script.write_text(_GUARDED_SCRIPT)
    result = subprocess.run(
        [sys.executable, str(script)],
        env=os.environ
        | {"GT4PY_BUILD_JOBS_MODE": "process", "GT4PY_BUILD_CACHE_DIR": str(tmp_path / "cache")},
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stderr
