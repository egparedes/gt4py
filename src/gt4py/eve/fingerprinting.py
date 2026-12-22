# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""
Fingerprints: hashes of the content of any Python object.

A fingerprint is a fold (see `trees.TreeDefinition.fold()`) over a tree which contains everything
that makes an object different from another one. In a *content tree*, the only leaves are the
values of `PRIMITIVE_TYPES`. Any other object is a branch, e.g. the children of a function are its
code and its default arguments, and the children of a type are its name.

There are two content trees:

- `STRICT_CONTENT_TREE`: classes, functions and modules are identified by the name under which they
  can be imported, and it is an error if they cannot. The fingerprint of an object is the same in
  all processes, so it can be used for persistent caches. The class of an instance is only
  included by name, without this check.
- `LENIENT_CONTENT_TREE`: accepts also local classes and functions. Its fingerprints can only be
  used inside of one process.

For a different meaning of "content", extend one of them. For example, to ignore a node field:

    >>> from gt4py import eve
    >>> class Name(eve.Node):
    ...     name: str
    ...     comment: str
    >>> tree = STRICT_CONTENT_TREE.extended(
    ...     {Name: lambda cls: content_branch(cls, skip={"comment"})}
    ... )
    >>> fingerprint(Name(name="a", comment="b"), tree) == fingerprint(
    ...     Name(name="a", comment=""), tree
    ... )
    True
"""

from __future__ import annotations

import collections
import copyreg
import dataclasses
import enum
import functools
import struct
import sys
import types
from collections.abc import Callable, Collection, Sequence
from typing import Any, Final, TypeAlias
from unittest import mock

import xxhash

from . import datamodels, trees, utils


#: A function which returns the fingerprint of an object.
Fingerprinter: TypeAlias = Callable[[Any], str]

FIELD_METADATA_KEY: Final = "GT4PY_META"


def gt4py_metadata(**kwargs: Any) -> dict[str, dict[str, Any]]:
    """
    Create the metadata for a dataclass or datamodel field with GT4Py options.

    The option `fingerprint=False` excludes the field from the content trees.
    """
    return {FIELD_METADATA_KEY: kwargs}


# -- Digests --
#: Functions to turn the leaves of content trees into bytes.
_ENCODERS: Final[dict[type, Callable[[Any], bytes]]] = {
    type(None): lambda _: b"",
    bool: lambda value: b"1" if value else b"0",
    int: lambda value: str(int(value)).encode(),
    float: lambda value: struct.pack(">d", value),
    complex: lambda value: struct.pack(">dd", value.real, value.imag),
    str: lambda value: value.encode("utf-8", "surrogatepass"),
    bytes: bytes,
    bytearray: bytes,
}

PRIMITIVE_TYPES: Final = tuple(_ENCODERS)


@functools.cache
def _encoder(cls: type) -> Callable[[Any], bytes]:
    for base in cls.__mro__:
        if base in _ENCODERS:
            return _ENCODERS[base]
    raise TypeError(f"Cannot fingerprint '{cls.__name__}': only primitive types can be leaves.")


@functools.cache
def _class_name(cls: type) -> bytes:
    return utils.get_fully_qualified_name(cls).encode()


def _digest(obj: Any, branch: trees.Branch | None, digests: list[bytes]) -> bytes:
    cls: Any = type(obj)
    if branch is None:
        return xxhash.xxh64_digest(b"%b\0leaf\0%b" % (_class_name(cls), _encoder(cls)(obj)))

    if not branch.ordered:
        digests.sort()
    try:
        names = "\0".join(branch.keys(obj)).encode() if branch.keys is not None else b""
    except TypeError as error:
        raise TypeError(
            f"Cannot fingerprint '{cls.__name__}': the keys of a branch must be strings."
        ) from error
    # All digests have the same length, so their number makes it unambiguous.
    return xxhash.xxh64_digest(
        b"%b\0branch\0%d\0%b\0%b" % (_class_name(cls), len(digests), names, b"".join(digests))
    )


def _digest_cycle(levels: int) -> bytes:
    return xxhash.xxh64_digest(b"cycle\0%d" % levels)


def fingerprint(obj: Any, content_tree: trees.TreeDefinition) -> str:
    """Return the hash of everything that `obj` contains according to a content tree."""
    return content_tree.fold(obj, _digest, on_cycle=_digest_cycle).hex()


# -- Content of data classes and other objects --
def content_branch(cls: type, *, skip: Collection[str] = ()) -> trees.Branch:
    """
    Create the branch of content trees for a class without special rules.

    Attributes added to a subclass of one of the `PRIMITIVE_TYPES` are ignored, since its objects
    are leaves.

    The children are the fields of a dataclass or datamodel, except for those with
    `gt4py_metadata(fingerprint=False)`, or what `pickle` would store for any other class.

    Args:
        cls: The class.
        skip: Names of additional fields to be ignored.
    """
    if dataclasses.is_dataclass(cls):
        fields: Sequence[Any] = dataclasses.fields(cls)
    elif datamodels.is_datamodel(cls):
        fields = tuple(vars(datamodels.get_fields(cls)).values())  # a field can be called `values`
    elif issubclass(cls, mock.Mock):
        return trees.Branch(lambda obj: (id(obj),))
    else:
        return trees.Branch(_reduce)

    return trees.fields_branch(
        cls,
        (
            field.name
            for field in fields
            if field.name not in skip
            and field.metadata.get(FIELD_METADATA_KEY, {}).get("fingerprint", True)
        ),
    )


#: The result of `__reduce_ex__` must not depend on the Python version.
_PICKLE_PROTOCOL: Final = 2


def _reduce(obj: Any) -> tuple:
    cls = type(obj)
    try:
        # `pickle` also prefers the functions in `dispatch_table`, e.g. for NumPy's `ufunc`s.
        reducer = copyreg.dispatch_table.get(cls)
        reduced = reducer(obj) if reducer else obj.__reduce_ex__(_PICKLE_PROTOCOL)
    except Exception as error:
        raise TypeError(f"Cannot fingerprint object of type '{cls.__name__}'.") from error
    if isinstance(reduced, str):  # name of a global object
        return (getattr(obj, "__module__", ""), reduced)
    create, args, state, list_items, dict_items, set_state = (*reduced, None, None, None, None)[:6]
    return (create, args, state, tuple(list_items or ()), tuple(dict_items or ()), set_state)


_BUILTIN_CONTAINERS: Final = (tuple, list, set, frozenset, dict)


def _container_branch(
    children: Callable[[Any], tuple], *, ordered: bool = True
) -> Callable[[type], trees.Branch]:
    """Create a rule for a collection, whose subclasses can have additional attributes."""

    def children_and_attributes(obj: Any) -> tuple:
        attributes = object.__getstate__(obj)  # also those in `__slots__`
        return (*children(obj), (b"__state__", attributes)) if attributes else children(obj)

    return lambda cls: trees.Branch(
        children if cls in _BUILTIN_CONTAINERS else children_and_attributes, ordered=ordered
    )


_ENUM_MEMBER: Final[trees.Branch] = trees.Branch(lambda obj: (type(obj), obj.name, obj.value))


def _primitive_or_enum(cls: type) -> trees.Branch | None:
    return _ENUM_MEMBER if issubclass(cls, enum.Enum) else trees.LEAF  # e.g. an `enum.IntEnum`


# -- Content of classes, functions and modules --
def _is_importable(obj: Any) -> bool:
    """Check if the qualified name of `obj` identifies it, now and in other processes."""
    if isinstance(obj, types.ModuleType):
        return sys.modules.get(obj.__name__) is obj
    target: Any = sys.modules.get(getattr(obj, "__module__", None) or "")
    for name in (getattr(obj, "__qualname__", None) or obj.__name__).split("."):
        # `<locals>` and `<lambda>` are never the name of an attribute
        target = getattr(target, name, None)
    return target is obj


def _name(obj: Any) -> tuple[str]:
    return (utils.get_fully_qualified_name(obj),)


def _importable_name(obj: Any) -> tuple[str]:
    if not _is_importable(obj):
        raise TypeError(
            f"'{utils.get_fully_qualified_name(obj)}' is not importable under its qualified name "
            "(e.g. since it is a local or redefined object, or a lambda function), so the name "
            "cannot be used to identify it."
        )
    return _name(obj)


def _function_content(func: types.FunctionType) -> tuple:
    if _is_importable(func):
        return _name(func)
    # Global variables are only included by name, as part of the code.
    return (
        func.__qualname__,
        func.__code__,
        func.__defaults__,
        func.__kwdefaults__,
        func.__closure__,
    )


def _cell_content(cell: types.CellType) -> tuple:
    try:
        return (cell.cell_contents,)
    except ValueError:  # empty cell
        return ()


_CODE_ATTRIBUTES: Final = (
    "co_name",
    "co_code",
    "co_consts",  # with the code of inner functions
    "co_names",
    "co_varnames",
    "co_freevars",
    "co_cellvars",
    "co_argcount",
    "co_posonlyargcount",
    "co_kwonlyargcount",
    "co_flags",
)


# -- Content trees --
_items = _container_branch(lambda obj: tuple(obj.items()), ordered=False)

STRICT_CONTENT_TREE: Final = trees.TreeDefinition(
    {
        **dict.fromkeys(PRIMITIVE_TYPES, _primitive_or_enum),
        enum.Enum: _ENUM_MEMBER,
        tuple: _container_branch(tuple),
        list: _container_branch(tuple),
        set: _container_branch(tuple, ordered=False),
        frozenset: _container_branch(tuple, ordered=False),
        dict: _items,
        utils.Namespace: trees.Branch(lambda obj: tuple(vars(obj).items()), ordered=False),
        collections.OrderedDict: _container_branch(lambda obj: tuple(obj.items())),
        collections.defaultdict: _container_branch(lambda obj: (obj.default_factory, dict(obj))),
        enum.EnumMeta: trees.Branch(lambda cls: (*_name(cls), *((m.name, m.value) for m in cls))),
        type: trees.Branch(_importable_name),
        types.FunctionType: trees.Branch(_importable_name),
        types.BuiltinFunctionType: trees.Branch(_importable_name),
        types.ModuleType: trees.Branch(_importable_name),
    },
    default=content_branch,
)

LENIENT_CONTENT_TREE: Final = STRICT_CONTENT_TREE.extended(
    {
        type: trees.Branch(_name),
        types.FunctionType: trees.Branch(_function_content),
        types.BuiltinFunctionType: trees.Branch(_name),  # without the object of a method
        types.ModuleType: trees.Branch(_name),
        types.CodeType: lambda cls: trees.fields_branch(cls, _CODE_ATTRIBUTES),
        types.CellType: trees.Branch(_cell_content),
    }
)


def strict_fingerprinter(obj: Any) -> str:
    """Fingerprint for persistent caches, see `STRICT_CONTENT_TREE`."""
    return fingerprint(obj, STRICT_CONTENT_TREE)


def lenient_fingerprinter(obj: Any) -> str:
    """Fingerprint for caches in memory, see `LENIENT_CONTENT_TREE`."""
    return fingerprint(obj, LENIENT_CONTENT_TREE)
