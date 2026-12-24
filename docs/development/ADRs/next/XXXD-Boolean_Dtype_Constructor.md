---
tags: [frontend, semantics, api]
---

<!--
Placeholder number "XXXD". It is replaced by the next free ADR number when the
ADR merges.
-->

# Boolean Dtype Constructor: `gt4py.next.bool` is NumPy's `bool`

- **Status**: draft, decided by the author and not yet reviewed by the maintainers
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-10
- **Updated**: 2026-12-10

In the context of the scalar semantics of ADR XXXB, facing a `bool` dtype whose only constructor is Python's own `bool`, which ADR XXXB does not allow to be called in a definition, we decided that `gt4py.next.bool` is NumPy's `bool` (`numpy.bool`), the dtype constructor of `bool`, as `gt4py.next.int32` is NumPy's `int32`. We considered a new name and having no constructor, and we accept that a module that imports `bool` from `gt4py.next` gets NumPy's `bool` in its plain Python code as well.

## Context

- `gt4py.next` exports one name per dtype, used both as an annotation and as a constructor (`int32(1)`, `float64(2.0)`). For the ten numeric dtypes these are NumPy's scalar types, imported from `numpy` in `ffront/fbuiltins.py`. For `bool` it is Python's own `bool`, re-exported together with `int`, `float` and `tuple` (`fbuiltins.py:11`, `src/gt4py/next/__init__.py:58`).
- ADR XXXB rule 1 rejects a Python number where it would need a dtype of its own (`return True`, `c: bool = True`), and rejects calls of Python's `int`, `float` and `bool` in a definition, because in Python execution they give Python numbers. With both rules, nothing gives a typed `bool` constant where no context does.
- In embedded execution a call of `gt4py.next.bool` gives a Python `bool` today. With `from gt4py.next import bool`, `x ^ ~bool(True)` gives `not x` on embedded NumPy and array-api-strict, because Python's `~True` is `-2` (with a `DeprecationWarning` since Python 3.12). It gives `x` on `roundtrip`, `gtfn` and DaCe, which follow the frontend's typing of `bool(True)` as `bool` (issue draft 23).
- The Python array API standard names its boolean dtype `bool` (version 2025.12), and NumPy 2 uses the same name for its boolean scalar type: `numpy.bool` is `numpy.bool_`. GT4Py requires NumPy 2.1 or later. `~numpy.bool(True)` is `False`.
- The frontend already handles `numpy.bool`. It is the `bool` dtype as a scalar annotation, inside `Field[...]`, and as the dtype argument of `astype`, and a call of it in a definition is accepted; embedded execution and `roundtrip` agree on the result. `type_translation` gives `numpy.bool` and Python's `bool` the same `ConstructorType`.

## Decision

- `gt4py.next.bool` is `numpy.bool`. After `from gt4py.next import bool`, `bool(True)` in a definition is a value of dtype `bool` on every backend, embedded execution included.
- Python's `bool` keeps its meaning as an annotation, the `bool` dtype, and its calls stay rejected in a definition (ADR XXXB rule 1). Since both objects get the same `ConstructorType`, the frontend tells them apart by the object before typing the call, not by the name `bool`.
- `gt4py.next.int` and `gt4py.next.float` stay Python's `int` and `float`, for annotations only: `int` and `float` are not dtype names of the standard, and `int64` and `float64` are their constructors.
- `fbuiltins` keeps Python's `bool` for its own code (its `-> bool` annotations) and in `PYTHON_TYPE_BUILTINS`; only the exported name changes, and `TYPE_BUILTINS` gains `numpy.bool`.
- This change lands before, or together with, the rejection of calls of Python's `bool` (ADR XXXB, issue draft 22). At `main` the two are one object, and the rejection alone would leave `bool` without a constructor.

**Status at `main`:** not implemented (issue draft 23).

## Consequences

- A typed `bool` constant can be written anywhere: `return bool(True)`, `c: bool = bool(False)`.
- `~bool(True)` is `False` on every backend.
- A module that imports `bool` from `gt4py.next`, or uses `gtx.bool` in plain Python code, gets NumPy's `bool` there as well: `bool([])` is an empty array instead of `False`, `isinstance(True, bool)` is `False`, and `bool(1) + bool(1)` is `True` instead of `2`. No module of this repository imports `bool` from `gt4py.next`, and its one use of `gtx.bool` is an annotation (`tests/next_tests/integration_tests/feature_tests/ffront_tests/test_scalar_args.py`). Code outside the repository was not surveyed.
- Type checkers see `numpy.bool` where client code annotates with `gtx.bool`. The repository's `typing_tests` do not use `gtx.bool`; the effect on users' type checking was not verified.
- It is a breaking change for code that relies on `gtx.bool` being Python's `bool`. It needs a changelog entry, without a deprecation period, as for the changes of ADR XXXB.

## Alternatives considered

### A new name for the constructor (`bool_`, `boolean`)

- Good, because `gt4py.next.bool` stays Python's `bool`, and importing it changes nothing in plain Python code.
- Bad, because the dtype would have two names in `gt4py.next`, and neither the standard nor NumPy 2 calls it `bool_` or `boolean`.

### No constructor: a typed `bool` constant comes from its context

- Good, because the API does not change.
- Bad, because `return True` and `c: bool = True` have no valid spelling; one has to write `b | ~b` or a comparison.

### Keep Python's `bool` as the constructor

- Good, because it is today's spelling.
- Bad, because embedded execution computes with a Python `bool`, and `~bool(True)` is `-2` there. ADR XXXB rejects calls of Python's `bool` for this reason.

## References

- [ADR XXXA - Language Reference and Conformance Suite](XXXA-Language_Reference_and_Conformance_Suite.md)
- [ADR XXXB - Scalar Semantics](XXXB-Scalar_Semantics.md)
- Python array API standard, version 2025.12: data types.
