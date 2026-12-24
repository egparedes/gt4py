# Types

A program is valid if it is well formed ([syntax](syntax.md)) and well typed. This page gives the typing rules. `tests/next_tests/gtir_reference/type_checker.py` implements them one by one, separately from the type inference in `iterator/type_system`.

<!-- generated: rules-types -->

| Rule                                                                     | Statement                                                                    |
| ------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| [gtir-type-param](types.md#rule-gtir-type-param)                         | A parameter is a scalar, a field, or a tuple of them                         |
| [gtir-type-dims](types.md#rule-gtir-type-dims)                           | The dimensions of a field or domain have a fixed order                       |
| [gtir-type-function](types.md#rule-gtir-type-function)                   | A function can use the functions defined before it                           |
| [gtir-type-call](types.md#rule-gtir-type-call)                           | A call has as many arguments as the function has parameters                  |
| [gtir-type-temporary](types.md#rule-gtir-type-temporary)                 | A temporary is a field on its domain                                         |
| [gtir-type-set-at](types.md#rule-gtir-type-set-at)                       | The target, the value and the domain have the same structure                 |
| [gtir-type-if-stmt](types.md#rule-gtir-type-if-stmt)                     | The condition of a statement is a `bool`                                     |
| [gtir-type-arith](types.md#rule-gtir-type-arith)                         | Arithmetic works on numbers of one type                                      |
| [gtir-type-math](types.md#rule-gtir-type-math)                           | Mathematical functions work on floating-point numbers                        |
| [gtir-type-power](types.md#rule-gtir-type-power)                         | `power` has the type of its base                                             |
| [gtir-type-compare](types.md#rule-gtir-type-compare)                     | A comparison of two scalars of one type is a `bool`                          |
| [gtir-type-logic](types.md#rule-gtir-type-logic)                         | Logical operations work on `bool`                                            |
| [gtir-type-cast](types.md#rule-gtir-type-cast)                           | `cast_` converts a scalar to a type builtin                                  |
| [gtir-type-if](types.md#rule-gtir-type-if)                               | The branches of `if_` have one type                                          |
| [gtir-type-tuple](types.md#rule-gtir-type-tuple)                         | The elements of a tuple are values                                           |
| [gtir-type-tuple-get](types.md#rule-gtir-type-tuple-get)                 | The index of `tuple_get` is a literal                                        |
| [gtir-type-map-tuple](types.md#rule-gtir-type-map-tuple)                 | `map_tuple` and `tree_map_tuple` apply a function to the elements of a tuple |
| [gtir-type-range](types.md#rule-gtir-type-range)                         | The bounds of a range are integers                                           |
| [gtir-type-domain](types.md#rule-gtir-type-domain)                       | A domain is a product of ranges                                              |
| [gtir-type-domain-set](types.md#rule-gtir-type-domain-set)               | Comparing a dimension with an integer gives a domain                         |
| [gtir-type-domain-range](types.md#rule-gtir-type-domain-range)           | `get_domain_range` gives two integers                                        |
| [gtir-type-offset](types.md#rule-gtir-type-offset)                       | The offset provider defines every `OffsetLiteral`                            |
| [gtir-type-shift](types.md#rule-gtir-type-shift)                         | A shift replaces a dimension of the position                                 |
| [gtir-type-deref](types.md#rule-gtir-type-deref)                         | An iterator can be dereferenced where its field is defined                   |
| [gtir-type-can-deref](types.md#rule-gtir-type-can-deref)                 | `can_deref` works on every iterator                                          |
| [gtir-type-lift](types.md#rule-gtir-type-lift)                           | `lift` turns a stencil into a function between iterators                     |
| [gtir-type-neighbors](types.md#rule-gtir-type-neighbors)                 | `neighbors` gives a list over the local dimension of the offset              |
| [gtir-type-list](types.md#rule-gtir-type-list)                           | A list has scalar elements                                                   |
| [gtir-type-map-list](types.md#rule-gtir-type-map-list)                   | `map_list` combines lists over one local dimension                           |
| [gtir-type-reduce](types.md#rule-gtir-type-reduce)                       | `reduce` keeps the type of its initial value                                 |
| [gtir-type-as-fieldop](types.md#rule-gtir-type-as-fieldop)               | `as_fieldop` applies a stencil on a domain                                   |
| [gtir-type-as-fieldop-domain](types.md#rule-gtir-type-as-fieldop-domain) | Without a domain, the dimensions follow from the iterators that are read     |
| [gtir-type-scan](types.md#rule-gtir-type-scan)                           | `scan` keeps the type of its state                                           |
| [gtir-type-broadcast](types.md#rule-gtir-type-broadcast)                 | `broadcast` adds dimensions                                                  |
| [gtir-type-index](types.md#rule-gtir-type-index)                         | `index` is a field of integers                                               |
| [gtir-type-concat-where](types.md#rule-gtir-type-concat-where)           | `concat_where` combines two fields of one type                               |

<!-- end generated: rules-types -->

The rule of each builtin:

<!-- generated: builtins -->

| Builtins                                                                                                                                                                                                  | Typing rule                                                    |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| `plus`, `minus`, `multiplies`, `divides`, `floordiv`, `mod`, `minimum`, `maximum`, `fmod`, `abs`, `neg`                                                                                                   | [gtir-type-arith](types.md#rule-gtir-type-arith)               |
| `sin`, `cos`, `tan`, `arcsin`, `arccos`, `arctan`, `sinh`, `cosh`, `tanh`, `arcsinh`, `arccosh`, `arctanh`, `sqrt`, `cbrt`, `exp`, `log`, `gamma`, `floor`, `ceil`, `trunc`, `isfinite`, `isinf`, `isnan` | [gtir-type-math](types.md#rule-gtir-type-math)                 |
| `power`                                                                                                                                                                                                   | [gtir-type-power](types.md#rule-gtir-type-power)               |
| `eq`, `not_eq`, `less`, `less_equal`, `greater`, `greater_equal`                                                                                                                                          | [gtir-type-compare](types.md#rule-gtir-type-compare)           |
| `and_`, `or_`, `xor_`, `not_`                                                                                                                                                                             | [gtir-type-logic](types.md#rule-gtir-type-logic)               |
| `cast_`, `bool`, `int8`, `int16`, `int32`, `int64`, `uint8`, `uint16`, `uint32`, `uint64`, `float32`, `float64`                                                                                           | [gtir-type-cast](types.md#rule-gtir-type-cast)                 |
| `if_`                                                                                                                                                                                                     | [gtir-type-if](types.md#rule-gtir-type-if)                     |
| `make_tuple`                                                                                                                                                                                              | [gtir-type-tuple](types.md#rule-gtir-type-tuple)               |
| `tuple_get`                                                                                                                                                                                               | [gtir-type-tuple-get](types.md#rule-gtir-type-tuple-get)       |
| `map_tuple`, `tree_map_tuple`                                                                                                                                                                             | [gtir-type-map-tuple](types.md#rule-gtir-type-map-tuple)       |
| `named_range`                                                                                                                                                                                             | [gtir-type-range](types.md#rule-gtir-type-range)               |
| `cartesian_domain`, `unstructured_domain`                                                                                                                                                                 | [gtir-type-domain](types.md#rule-gtir-type-domain)             |
| `get_domain_range`                                                                                                                                                                                        | [gtir-type-domain-range](types.md#rule-gtir-type-domain-range) |
| `shift`                                                                                                                                                                                                   | [gtir-type-shift](types.md#rule-gtir-type-shift)               |
| `deref`                                                                                                                                                                                                   | [gtir-type-deref](types.md#rule-gtir-type-deref)               |
| `can_deref`                                                                                                                                                                                               | [gtir-type-can-deref](types.md#rule-gtir-type-can-deref)       |
| `lift`                                                                                                                                                                                                    | [gtir-type-lift](types.md#rule-gtir-type-lift)                 |
| `neighbors`                                                                                                                                                                                               | [gtir-type-neighbors](types.md#rule-gtir-type-neighbors)       |
| `make_const_list`, `list_get`                                                                                                                                                                             | [gtir-type-list](types.md#rule-gtir-type-list)                 |
| `map_list`                                                                                                                                                                                                | [gtir-type-map-list](types.md#rule-gtir-type-map-list)         |
| `reduce`                                                                                                                                                                                                  | [gtir-type-reduce](types.md#rule-gtir-type-reduce)             |
| `as_fieldop`                                                                                                                                                                                              | [gtir-type-as-fieldop](types.md#rule-gtir-type-as-fieldop)     |
| `scan`                                                                                                                                                                                                    | [gtir-type-scan](types.md#rule-gtir-type-scan)                 |
| `broadcast`                                                                                                                                                                                               | [gtir-type-broadcast](types.md#rule-gtir-type-broadcast)       |
| `index`                                                                                                                                                                                                   | [gtir-type-index](types.md#rule-gtir-type-index)               |
| `concat_where`                                                                                                                                                                                            | [gtir-type-concat-where](types.md#rule-gtir-type-concat-where) |

<!-- end generated: builtins -->

## Judgment and types

`Γ; O ⊢ e : τ` means that the expression `e` has the type `τ`, where `Γ` gives the types of the visible names and `O` the connectivities of the offset provider. The type depends on the _types_ of the connectivities, not on their tables.

```text
scalar      σ ::= bool | int8 | ... | uint64 | float32 | float64
entry       ε ::= σ | List[ε, L] | {ε₁, ..., εₙ}
value       τ ::= ε | Field[D̄, σ] | Field[D̄, List[ε, L]] | {τ₁, ..., τₙ}
iterator    ι ::= It[P̄, D̄, ε]
other       κ ::= Dim[A] | Range[A] | Domain[D̄] | Offset[A → B] | Offset[A × L → B] | (τ₁, ..., τₙ) → τ
```

- `A` and `B` are dimensions, `L` is a local dimension, and `D̄` and `P̄` are sets of dimensions.
- `List[ε, L]` is a list of neighbors over `L`. Its entries can be scalars, lists or tuples of these. `List[σ, _]` is a constant list, which fits any local dimension.
- `It[P̄, D̄, ε]` is an iterator at a position with the dimensions `P̄`, into data that is defined on `D̄` and has elements of type `ε`.
- Only a `value` can be an element of a tuple. Exceptions are the tuple of dimensions of `broadcast` and the tuple of domains of an assignment.

There are no implicit conversions. "Number" means any scalar type but `bool`, "integer" also excludes the floating-point types.

## Programs

<a id="rule-gtir-type-param"></a>

**gtir-type-param.** A parameter of a program is a scalar, a field with scalar elements, or a tuple of parameter types. A field with a local dimension is allowed: `Field[{A, L}, σ]`.

<a id="rule-gtir-type-dims"></a>

**gtir-type-dims.** A field or domain has each dimension at most once, and never a dimension together with its staggered counterpart. The dimensions are written in a fixed order: horizontal, local, vertical, and by name within a kind. It has at most one local dimension.

<a id="rule-gtir-type-function"></a>

**gtir-type-function.** The body of a function definition can use the parameters of the program and the functions defined before it. There is no recursion. The domains of temporaries and the statements can use all functions.

<a id="rule-gtir-type-temporary"></a>

**gtir-type-temporary.** If `D` is a domain on `D̄`, `temporary(domain=D, dtype=σ)` has the type `Field[D̄, σ]`. With a tuple of dtypes it is a tuple of such fields.

<a id="rule-gtir-type-set-at"></a>

**gtir-type-set-at.** A target is a field-typed parameter or temporary, an element of one that is a tuple, or a `make_tuple` of targets.

```text
Γ; O ⊢ t : Field[D̄, σ]    Γ; O ⊢ e : Field[D̄, σ]    Γ; O ⊢ D : Domain[D̄]
───────────────────────────────────────────────────────────────────────── gtir-type-set-at
Γ; O ⊢ t @ D ← e
```

If the target is a tuple, the value is a tuple of the same structure, and the rule holds for each element. The domain is then a tuple of domains with the same structure, or a single domain for all elements.

<a id="rule-gtir-type-if-stmt"></a>

**gtir-type-if-stmt.** The condition is a `bool` scalar, and both branches are well typed.

## Functions

<a id="rule-gtir-type-call"></a>

**gtir-type-call.** A call gives a function as many arguments as it has parameters. A type builtin is not a function; it can only be the second argument of `cast_`.

```text
Γ, x̄ : τ̄; O ⊢ e : τ            Γ; O ⊢ f : (τ̄) → τ    Γ; O ⊢ ē : τ̄
──────────────────────────      ────────────────────────────────── gtir-type-call
Γ; O ⊢ λ(x̄) → e : (τ̄) → τ      Γ; O ⊢ f(ē) : τ
```

- Lambdas and function definitions are monomorphic: all applications of one function have arguments of the same types. The positions `P̄` of iterators do not count, because a lifted stencil is applied at several positions. Builtins are polymorphic.
- A function is checked where it is applied. One that is never applied is not checked.

## Scalars

<a id="rule-gtir-type-arith"></a>

**gtir-type-arith.** `plus`, `minus`, `multiplies`, `divides`, `floordiv`, `mod`, `minimum` and `maximum` take two operands of the same number type and give that type, also `divides` on integers. `abs` and `neg` do so for one operand. `fmod` requires a floating-point type.

<a id="rule-gtir-type-math"></a>

**gtir-type-math.** The mathematical functions take a floating-point number and give the same type; `isfinite`, `isinf` and `isnan` give `bool`.

<a id="rule-gtir-type-power"></a>

**gtir-type-power.** `power(b, e)` has the type of `b`. Both are numbers, of possibly different types, but an integer base needs an integer exponent.

<a id="rule-gtir-type-compare"></a>

**gtir-type-compare.** A comparison of two scalars of the same type is a `bool`. `eq` and `not_eq` also compare `bool`, the others only numbers.

<a id="rule-gtir-type-logic"></a>

**gtir-type-logic.** `and_`, `or_`, `xor_` and `not_` take and give `bool`. `and_` and `or_` also combine domains, see [gtir-type-domain-set](#rule-gtir-type-domain-set).

<a id="rule-gtir-type-cast"></a>

**gtir-type-cast.** `cast_(e, σ)` has the type `σ` if `e` is a scalar. The second argument is the name of a type builtin.

<a id="rule-gtir-type-if"></a>

**gtir-type-if.** The condition of `if_` is a `bool` scalar. The branches have the same type, which is the type of the result. A constant list fits another list with the same elements. Two iterators at positions with the same dimensions can also be branches; their elements must have the same type where the result is dereferenced.

## Tuples

<a id="rule-gtir-type-tuple"></a>

**gtir-type-tuple.** `make_tuple(e₁, ..., eₙ)` has the type `{τ₁, ..., τₙ}` for values `eᵢ : τᵢ`. A function or an iterator cannot be an element.

<a id="rule-gtir-type-tuple-get"></a>

**gtir-type-tuple-get.** `tuple_get(i, t)` has the type `τᵢ` if `t : {τ₀, ..., τₙ₋₁}`. The index is an integer literal with `0 ≤ i < n`, because the type depends on it.

<a id="rule-gtir-type-map-tuple"></a>

**gtir-type-map-tuple.** `map_tuple(f)(t)` applies `f` to each element of the tuple `t`, and `tree_map_tuple(f)(t)` to each element that is not a tuple, at any depth. The result has the same structure. A lambda is monomorphic, so it fits only elements of one type.

## Domains

<a id="rule-gtir-type-range"></a>

**gtir-type-range.** `named_range(A, a, b)` has the type `Range[A]` for integers `a` and `b` of any width. `∞` and `-∞` have the type `int32`.

<a id="rule-gtir-type-domain"></a>

**gtir-type-domain.** `cartesian_domain` and `unstructured_domain` of ranges on `A₁, ..., Aₙ` have the type `Domain[{A₁, ..., Aₙ}]`. The order of the ranges follows [gtir-type-dims](#rule-gtir-type-dims). There can be no range at all.

<a id="rule-gtir-type-domain-set"></a>

**gtir-type-domain-set.** A comparison between a dimension `A` and an integer has the type `Domain[{A}]`. `and_` and `or_` of two domains have the union of their dimensions. There is no complement and no `xor_` of domains.

<a id="rule-gtir-type-domain-range"></a>

**gtir-type-domain-range.** `get_domain_range(f, A)` has the type `{int32, int32}` if `f` is a field and `A` one of its dimensions.

## Iterators

<a id="rule-gtir-type-offset"></a>

**gtir-type-offset.** The offset `oₒ` has the type `Offset[A × L → B]` if the offset provider has a connectivity from `A` and the local dimension `L` to `B` for `o`. `A → B` has the type `Offset[A → B]`.

<a id="rule-gtir-type-shift"></a>

**gtir-type-shift.** `shift` takes pairs of an offset and an integer index, which does not need to be a literal, and gives a function between iterators. Each pair replaces one dimension of the position, from left to right:

```text
Γ; O ⊢ x : It[P̄, D̄, ε]    Γ; O ⊢ o : Offset[A → B] or Offset[A × L → B]    A ∈ P̄
────────────────────────────────────────────────────────────────────────────── gtir-type-shift
Γ; O ⊢ shift(o, i)(x) : It[P̄ \ {A} ∪ {B}, D̄, ε]
```

<a id="rule-gtir-type-deref"></a>

**gtir-type-deref.** The position needs all dimensions on which the data is defined. It can have more: a field on `K` can be read at a position on `I` and `K`.

```text
Γ; O ⊢ x : It[P̄, D̄, ε]    D̄ ⊆ P̄
──────────────────────────────── gtir-type-deref
Γ; O ⊢ deref(x) : ε
```

<a id="rule-gtir-type-can-deref"></a>

**gtir-type-can-deref.** `can_deref(x)` is a `bool` for every iterator `x`. It asks whether the position is valid, and not whether the data is defined there, so `D̄ ⊆ P̄` is not required.

<a id="rule-gtir-type-lift"></a>

**gtir-type-lift.** `lift(s)` takes iterators and gives an iterator at the position of the first one. Without arguments, it can be dereferenced at every position. Dereferencing it, possibly after shifts, applies `s` to the arguments after the same shifts. Its elements have the type that `s` gives, and `s` has to be well typed at the positions where that happens.

## Lists

<a id="rule-gtir-type-neighbors"></a>

**gtir-type-neighbors.** `neighbors(o, x)` has the type `List[ε, L]` if `o : Offset[A × L → B]`, and `deref(shift(o, i)(x))` has the type `ε`. A Cartesian offset has no neighbors.

<a id="rule-gtir-type-list"></a>

**gtir-type-list.** `make_const_list(e)` has the type `List[σ, _]` for a scalar `e : σ`. `list_get(i, l)` has the type `ε` for an integer `i` and `l : List[ε, L]`. Dereferencing an iterator into a field on `D̄ ∪ {L}` gives a `List[σ, L]`.

<a id="rule-gtir-type-map-list"></a>

**gtir-type-map-list.** `map_list(f)(l₁, ..., lₙ)` has the type `List[ε, L]` if `f` gives `ε` for the elements. All lists have the local dimension `L` or are constant, and at least one is not constant.

<a id="rule-gtir-type-reduce"></a>

**gtir-type-reduce.** `reduce(f, init)(l₁, ..., lₙ)` has the type `τ` of `init`, with lists as for `map_list`. The function takes the accumulator and one element of each list, and gives `τ` again.

## Fields

<a id="rule-gtir-type-as-fieldop"></a>

**gtir-type-as-fieldop.** `as_fieldop(s, D)` turns a stencil into a function between fields. Its arguments become iterators at positions on the domain.

```text
Γ; O ⊢ D : Domain[D̄]    Γ; O ⊢ fᵢ : φᵢ    Γ; O ⊢ s : (It[D̄, dims(φᵢ), elem(φᵢ)], ...) → ε
──────────────────────────────────────────────────────────────────────────────────────────── gtir-type-as-fieldop
Γ; O ⊢ as_fieldop(s, D)(f₁, ..., fₙ) : Field[D̄, ε]
```

- A scalar is a field without dimensions: `dims(σ) = ∅`.
- A local dimension becomes a list: `dims(Field[D̄ ∪ {L}, σ]) = D̄` and the element is `List[σ, L]`.
- A tuple of fields becomes one iterator of tuples, defined on the union of the dimensions.
- If `ε` is a tuple, the result is a tuple of fields.

The stencil can use the visible names, such as a scalar parameter of the program.

<a id="rule-gtir-type-as-fieldop-domain"></a>

**gtir-type-as-fieldop-domain.** Without a domain, `as_fieldop(s)` has the smallest `D̄` that the reads in `s` need. If the stencil dereferences an iterator into data on `E̅` after the shifts `o₁, ..., oₙ`, it needs the dimensions that these shifts turn into `E̅`: starting from `E̅`, every offset from `A` to `B`, the last one first, replaces `B` by `A` if `B` is in the set. `D̄` is the union over all these reads, and the axis of a `scan`. The rule for a given domain then applies with this `D̄`.

An argument that is not dereferenced does not count: `as_fieldop(λ(i) → 1.0)(f)` is a field without dimensions. The union has to be possible by [gtir-type-dims](#rule-gtir-type-dims): a stencil cannot read `IDim` and its staggered counterpart at one position.

<a id="rule-gtir-type-scan"></a>

**gtir-type-scan.** `scan(f, forward, init, A)` can only be the first argument of `as_fieldop`, and `A` is a dimension of the domain. `forward` is a `bool`, and `init : τ` is a scalar or a tuple of scalars. The function takes the state and the iterators, and gives the type `τ` again.

<a id="rule-gtir-type-broadcast"></a>

**gtir-type-broadcast.** `broadcast(f, {A₁, ..., Aₙ})` has the type `Field[{A₁, ..., Aₙ}, σ]` if `f` is a scalar or a field with elements `σ` and has no other dimensions.

<a id="rule-gtir-type-index"></a>

**gtir-type-index.** `index(A)` has the type `Field[{A}, int32]`.

<a id="rule-gtir-type-concat-where"></a>

**gtir-type-concat-where.** `concat_where(D, f, g)` takes a domain and two fields or scalars whose elements have the same type, with constant lists as in [gtir-type-if](#rule-gtir-type-if). The result has the union of the dimensions of `D`, `f` and `g`. If `f` and `g` are tuples, they have the same structure, and the rule holds for each pair of elements.
