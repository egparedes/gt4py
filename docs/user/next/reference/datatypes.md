# Types

This chapter defines the types of the scalar fragment: the scalar dtypes,
tuples and named collections, and how annotations denote them. Field types
belong to the field layer.

<!-- generated: rules-datatypes -->

| Rule                                                                          | Statement                                                                                              | Status                                                 |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| {ref}`type-scalar <rule-type-scalar>`                                         | The scalar types are the eleven dtypes; `int`, `float` and `bool` denote `int64`, `float64` and `bool` | implemented                                            |
| {ref}`type-param <rule-type-param>`                                           | A parameter type is a scalar type, a tuple of parameter types or a named collection; `str` is not      | proposed (issue draft `18-parameter-kinds-and-str`)    |
| {ref}`type-annotation <rule-type-annotation>`                                 | An annotation is a type expression, a string holding one, or a `type` alias                            | implemented                                            |
| {ref}`type-tuple-index <rule-type-tuple-index>`                               | A tuple is indexed by an integer literal within its length                                             | implemented                                            |
| {ref}`type-tuple-nonempty <rule-type-tuple-nonempty>`                         | A tuple has at least one element: `()` and `tuple[()]` are rejected                                    | proposed (issue draft `25-empty-tuple`)                |
| {ref}`type-named-collection <rule-type-named-collection>`                     | A named collection is a module-level `NamedTuple` or dataclass without defaults                        | implemented                                            |
| {ref}`type-named-collection-inherited <rule-type-named-collection-inherited>` | A dataclass named collection has the fields `dataclasses.fields` reports, inherited ones included      | proposed (issue draft `02-inherited-dataclass-fields`) |

<!-- end generated: rules-datatypes -->

(rule-type-scalar)=

## `type-scalar`: scalar types

The scalar types are the eleven dtypes below. Their kinds are used throughout
the reference: the numeric dtypes are the signed integer, unsigned integer and
floating-point ones; `bool` is not numeric. There is no implicit conversion
between dtypes: two values of different dtypes never combine without an
explicit conversion. The Python annotations `int`, `float` and `bool` denote
`int64`, `float64` and `bool`. They cannot be called in a definition
({ref}`rule-lit-python-type-call`). Each dtype has a constructor of the same
name in `gt4py.next`; for `bool` it is `bool` of `gt4py.next`, not Python's
({ref}`rule-lit-constructor`).

<!-- generated: dtypes -->

| Dtype     | Kind             | Bits | Python annotation |
| --------- | ---------------- | ---- | ----------------- |
| `bool`    | `bool`           |      | `bool`            |
| `int8`    | signed integer   | 8    |                   |
| `int16`   | signed integer   | 16   |                   |
| `int32`   | signed integer   | 32   |                   |
| `int64`   | signed integer   | 64   | `int`             |
| `uint8`   | unsigned integer | 8    |                   |
| `uint16`  | unsigned integer | 16   |                   |
| `uint32`  | unsigned integer | 32   |                   |
| `uint64`  | unsigned integer | 64   |                   |
| `float32` | floating-point   | 32   |                   |
| `float64` | floating-point   | 64   | `float`           |

<!-- end generated: dtypes -->

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/scalar_python_annotations.py
:start-at: import
:caption: Accepted: Python annotations (`datatypes/scalar_python_annotations`)
```

(rule-type-param)=

## `type-param`: parameter types

A parameter type is a scalar type, a tuple of parameter types, or a named
collection. `str` is not a parameter type.

**Proposed.** GT4Py accepts `str` parameters today (issue draft 18).

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/param_tuple.py
:start-at: import
:caption: Accepted: a nested tuple (`datatypes/param_tuple`)
```

(rule-type-annotation)=

## `type-annotation`: annotations

An annotation is a type expression over the GT4Py types and the names of the
module, a string that holds one, or a name bound by a `type` statement. Any
other annotation is rejected, and so is an annotation that names an undefined
name.

**Known defect.** An undefined name in a parameter annotation crashes the
frontend with a `NameError` instead of a `DSLError` (issue draft 08).

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/annotation_type_alias.py
:start-at: import
:caption: Accepted: a `type` alias (`datatypes/annotation_type_alias`)
```

(rule-type-tuple-index)=

## `type-tuple-index`: tuple indexing

A tuple of length `n` is indexed with an integer literal `k`, with
`-n <= k < n`; a negative index counts from the end. The element has the type
of the tuple at that position. Any other index is rejected.

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/tuple_index_variable.py
:start-at: import
:caption: Rejected: an index that is not a literal (`datatypes/tuple_index_variable`)
```

(rule-type-tuple-nonempty)=

## `type-tuple-nonempty`: no empty tuple

A tuple has at least one element. The value `()` and the type `tuple[()]` are
rejected wherever they appear, including inside another tuple.

**Proposed.** GT4Py rejects `tuple[()]` as a parameter type today, but crashes
on `()` as a returned or bound value, and accepts it inside another tuple
(issue draft 25).

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/tuple_empty_element.py
:start-at: import
:caption: Rejected, proposed: an empty tuple inside a tuple (`datatypes/tuple_empty_element`)
```

(rule-type-named-collection)=

## `type-named-collection`: named collections

A named collection is a class defined at module level that is either a
`typing.NamedTuple` or a dataclass (frozen or not), without field defaults
and without a custom `__init__`. Its fields are the ones `dataclasses.fields`
reports, or the `NamedTuple` fields, in that order; each has a parameter type.

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/named_collection_dataclass.py
:start-at: import
:caption: Accepted: a frozen dataclass (`datatypes/named_collection_dataclass`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/datatypes/named_collection_default.py
:start-at: import
:caption: Rejected: a field default (`datatypes/named_collection_default`)
```

(rule-type-named-collection-inherited)=

## `type-named-collection-inherited`: inherited fields

A dataclass named collection that derives from another dataclass has the
inherited fields too, as `dataclasses.fields` reports them.

**Proposed.** GT4Py crashes on inherited fields today (issue draft 02).
