# Semantics

This page says what a well-typed program computes. The operations on scalars have [a page of their own](scalars.md). `tests/next_tests/gtir_reference/interpreter.py` implements the rules one by one, separately from the backends and the passes.

<!-- generated: rules-semantics -->

| Rule                                                                             | Statement                                                                                   |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| [gtir-sem-strict](semantics.md#rule-gtir-sem-strict)                             | An operation on `⊥` gives `⊥`, also if it does not need the operand                         |
| [gtir-sem-name](semantics.md#rule-gtir-sem-name)                                 | A name has the value of its innermost declaration around the use                            |
| [gtir-sem-call](semantics.md#rule-gtir-sem-call)                                 | A call gives the arguments to the parameters by value                                       |
| [gtir-sem-if](semantics.md#rule-gtir-sem-if)                                     | `if_` evaluates only the selected branch                                                    |
| [gtir-sem-tuple](semantics.md#rule-gtir-sem-tuple)                               | `tuple_get` gives the element that `make_tuple` was given                                   |
| [gtir-sem-map-tuple](semantics.md#rule-gtir-sem-map-tuple)                       | `map_tuple` and `tree_map_tuple` apply a function to each element                           |
| [gtir-sem-domain](semantics.md#rule-gtir-sem-domain)                             | A domain is the set of positions in a product of half-open ranges                           |
| [gtir-sem-domain-set](semantics.md#rule-gtir-sem-domain-set)                     | Comparisons of a dimension and their combinations are sets of positions                     |
| [gtir-sem-domain-range](semantics.md#rule-gtir-sem-domain-range)                 | `get_domain_range` gives the range of the domain of a field                                 |
| [gtir-sem-field](semantics.md#rule-gtir-sem-field)                               | A field has elements on its domain only                                                     |
| [gtir-sem-shift](semantics.md#rule-gtir-sem-shift)                               | Shifts apply from left to right, and an invalid position stays invalid                      |
| [gtir-sem-shift-cartesian](semantics.md#rule-gtir-sem-shift-cartesian)           | A Cartesian shift adds the index to the coordinate                                          |
| [gtir-sem-shift-neighbor](semantics.md#rule-gtir-sem-shift-neighbor)             | A shift by a connectivity looks up a neighbor                                               |
| [gtir-sem-deref](semantics.md#rule-gtir-sem-deref)                               | `deref` gives the element at the position                                                   |
| [gtir-sem-can-deref](semantics.md#rule-gtir-sem-can-deref)                       | `can_deref` tells whether the position is valid                                             |
| [gtir-sem-lift](semantics.md#rule-gtir-sem-lift)                                 | A lifted stencil is applied where the iterator is dereferenced; pending decision            |
| [gtir-sem-neighbors](semantics.md#rule-gtir-sem-neighbors)                       | `neighbors` gives a list with an entry for each neighbor that exists                        |
| [gtir-sem-list-field](semantics.md#rule-gtir-sem-list-field)                     | A field on a local dimension has lists as elements                                          |
| [gtir-sem-list](semantics.md#rule-gtir-sem-list)                                 | `list_get` gives the entry of a neighbor index                                              |
| [gtir-sem-map-list](semantics.md#rule-gtir-sem-map-list)                         | `map_list` applies a function to the entries at each index; pending decision                |
| [gtir-sem-reduce](semantics.md#rule-gtir-sem-reduce)                             | `reduce` combines the entries in the order of their indices; pending decision               |
| [gtir-sem-as-fieldop](semantics.md#rule-gtir-sem-as-fieldop)                     | `as_fieldop` applies the stencil at each position of its domain                             |
| [gtir-sem-as-fieldop-argument](semantics.md#rule-gtir-sem-as-fieldop-argument)   | An argument can have fewer dimensions than the position                                     |
| [gtir-sem-as-fieldop-no-domain](semantics.md#rule-gtir-sem-as-fieldop-no-domain) | Without a domain, a field operator has a value at every position                            |
| [gtir-sem-broadcast](semantics.md#rule-gtir-sem-broadcast)                       | `broadcast` repeats a value along new dimensions                                            |
| [gtir-sem-index](semantics.md#rule-gtir-sem-index)                               | `index` gives the coordinate of the position                                                |
| [gtir-sem-concat-where](semantics.md#rule-gtir-sem-concat-where)                 | `concat_where` selects one of two fields at each position                                   |
| [gtir-sem-scan](semantics.md#rule-gtir-sem-scan)                                 | `scan` passes a state along an axis                                                         |
| [gtir-sem-demand](semantics.md#rule-gtir-sem-demand)                             | The positions that a statement needs follow from its text and its domains; pending decision |
| [gtir-sem-scan-start](semantics.md#rule-gtir-sem-scan-start)                     | A `scan` starts at the first level that is needed; pending decision                         |
| [gtir-sem-program](semantics.md#rule-gtir-sem-program)                           | Statements run in order and change parameters and temporaries                               |
| [gtir-sem-temporary](semantics.md#rule-gtir-sem-temporary)                       | A temporary has no elements until they are assigned                                         |
| [gtir-sem-set-at](semantics.md#rule-gtir-sem-set-at)                             | An assignment changes the target on its domain only                                         |
| [gtir-sem-set-at-tuple](semantics.md#rule-gtir-sem-set-at-tuple)                 | An assignment to a tuple assigns each element                                               |
| [gtir-sem-set-at-overlap](semantics.md#rule-gtir-sem-set-at-overlap)             | An assignment can read what it assigns only at the same position                            |
| [gtir-sem-if-stmt](semantics.md#rule-gtir-sem-if-stmt)                           | A conditional statement runs one of its branches                                            |

<!-- end generated: rules-semantics -->

## What builtins compute

<!-- generated: meanings -->

| Builtins                                                                                                                                          | Rule on the value                                                |
| ------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `plus`, `minus`, `multiplies`, `neg`, `abs`                                                                                                       | [gtir-scalar-integer](scalars.md#rule-gtir-scalar-integer)       |
| `divides`                                                                                                                                         | [gtir-scalar-divides](scalars.md#rule-gtir-scalar-divides)       |
| `floordiv`                                                                                                                                        | [gtir-scalar-floordiv](scalars.md#rule-gtir-scalar-floordiv)     |
| `mod`                                                                                                                                             | [gtir-scalar-mod](scalars.md#rule-gtir-scalar-mod)               |
| `fmod`                                                                                                                                            | [gtir-scalar-fmod](scalars.md#rule-gtir-scalar-fmod)             |
| `minimum`, `maximum`                                                                                                                              | [gtir-scalar-minimum](scalars.md#rule-gtir-scalar-minimum)       |
| `power`                                                                                                                                           | [gtir-scalar-power](scalars.md#rule-gtir-scalar-power)           |
| `sin`, `cos`, `tan`, `arcsin`, `arccos`, `arctan`, `sinh`, `cosh`, `tanh`, `arcsinh`, `arccosh`, `arctanh`, `sqrt`, `cbrt`, `exp`, `log`, `gamma` | [gtir-scalar-math](scalars.md#rule-gtir-scalar-math)             |
| `floor`, `ceil`, `trunc`                                                                                                                          | [gtir-scalar-rounding](scalars.md#rule-gtir-scalar-rounding)     |
| `isfinite`, `isinf`, `isnan`                                                                                                                      | [gtir-scalar-predicates](scalars.md#rule-gtir-scalar-predicates) |
| `eq`, `not_eq`, `less`, `less_equal`, `greater`, `greater_equal`                                                                                  | [gtir-scalar-compare](scalars.md#rule-gtir-scalar-compare)       |
| `and_`, `or_`, `xor_`, `not_`                                                                                                                     | [gtir-scalar-logic](scalars.md#rule-gtir-scalar-logic)           |
| `cast_`, `bool`, `int8`, `int16`, `int32`, `int64`, `uint8`, `uint16`, `uint32`, `uint64`, `float32`, `float64`                                   | [gtir-scalar-cast](scalars.md#rule-gtir-scalar-cast)             |
| `if_`                                                                                                                                             | [gtir-sem-if](semantics.md#rule-gtir-sem-if)                     |
| `make_tuple`, `tuple_get`                                                                                                                         | [gtir-sem-tuple](semantics.md#rule-gtir-sem-tuple)               |
| `map_tuple`, `tree_map_tuple`                                                                                                                     | [gtir-sem-map-tuple](semantics.md#rule-gtir-sem-map-tuple)       |
| `named_range`, `cartesian_domain`, `unstructured_domain`                                                                                          | [gtir-sem-domain](semantics.md#rule-gtir-sem-domain)             |
| `get_domain_range`                                                                                                                                | [gtir-sem-domain-range](semantics.md#rule-gtir-sem-domain-range) |
| `shift`                                                                                                                                           | [gtir-sem-shift](semantics.md#rule-gtir-sem-shift)               |
| `deref`                                                                                                                                           | [gtir-sem-deref](semantics.md#rule-gtir-sem-deref)               |
| `can_deref`                                                                                                                                       | [gtir-sem-can-deref](semantics.md#rule-gtir-sem-can-deref)       |
| `lift`                                                                                                                                            | [gtir-sem-lift](semantics.md#rule-gtir-sem-lift)                 |
| `neighbors`                                                                                                                                       | [gtir-sem-neighbors](semantics.md#rule-gtir-sem-neighbors)       |
| `make_const_list`, `list_get`                                                                                                                     | [gtir-sem-list](semantics.md#rule-gtir-sem-list)                 |
| `map_list`                                                                                                                                        | [gtir-sem-map-list](semantics.md#rule-gtir-sem-map-list)         |
| `reduce`                                                                                                                                          | [gtir-sem-reduce](semantics.md#rule-gtir-sem-reduce)             |
| `as_fieldop`                                                                                                                                      | [gtir-sem-as-fieldop](semantics.md#rule-gtir-sem-as-fieldop)     |
| `broadcast`                                                                                                                                       | [gtir-sem-broadcast](semantics.md#rule-gtir-sem-broadcast)       |
| `index`                                                                                                                                           | [gtir-sem-index](semantics.md#rule-gtir-sem-index)               |
| `concat_where`                                                                                                                                    | [gtir-sem-concat-where](semantics.md#rule-gtir-sem-concat-where) |
| `scan`                                                                                                                                            | [gtir-sem-scan](semantics.md#rule-gtir-sem-scan)                 |

<!-- end generated: meanings -->

## Profiles

A backend does not need to support the whole language. A _profile_ is a part of it, and a backend claims the profiles that it supports. It has to compute the right result for every valid program in them. It can reject a program with other constructs, but not compute something else.

<!-- generated: profiles -->

| Profile    | Contents                                                                    | Added constructs                                                                                                                                                                                                                         | Claimed by                          |
| ---------- | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| `field`    | What the frontend emits, and the same with explicit domains                 |                                                                                                                                                                                                                                          | `roundtrip`, `gtir`, `gtfn`, `dace` |
| `iterator` | More forms of stencils and fields, which only programs written by hand have | `lift`, `can_deref`, `index`, `map_tuple`, `tree_map_tuple`, several shifts of one iterator, `if_` between iterators, `reduce` with a lambda, shifts in a `scan`, a `concat_where` on a product of ranges, one domain for a tuple target | `roundtrip`, `gtir`, `gtfn`         |
| `lowered`  | What the passes add for the code generators                                 | `Temporary`, `IfStmt`                                                                                                                                                                                                                    | `roundtrip`, `gtir`                 |

<!-- end generated: profiles -->

## Values and notation

`⟦e⟧ρ` is the value of the expression `e`, where the environment `ρ` gives the values of the visible names. `ρ[x ↦ v]` is `ρ` with the value `v` for `x`. Values are:

- **Scalars** of a scalar type.
- **Tuples** `{v₁, ..., vₙ}` of values.
- **Domains**, which are sets of positions. A _position_ `p` gives an integer coordinate `p(A)` for each of its dimensions `A`. The invalid position `✗` is in no domain.
- **Fields**, which are partial functions from positions to elements. `f(p)` is the element at `p`.
- **Lists** over a local dimension, which have an entry for each neighbor index `0, ..., n - 1`. The entry is a value or _missing_, which is not `⊥`. A _constant list_ has the same value for every index.
- **Iterators** `(f, p)`: a value `f`, usually a field, and a position `p`, which can be `✗`. An iterator can also be the result of `lift`.
- **Functions** from values to a value.

`p[A ↦ i]` is the position `p` with the coordinate `i` for `A`, `p \ A` is `p` without the dimension `A`, and `p|D̄` is `p` with the dimensions `D̄` only.

## Undefined results

The undefined value `⊥` is the result of an operation that has no meaning, such as an integer division by zero. If a program would assign `⊥`, or needs it for a domain or for the condition of a statement, the result of the program is _undefined_: an implementation can compute anything or fail. Such a program is still valid.

<a id="rule-gtir-sem-strict"></a>

**gtir-sem-strict.** If an argument or the function of a call is `⊥`, the value of the call is `⊥`, also if the function does not use the argument. The only exception is [gtir-sem-if](#rule-gtir-sem-if). A tuple with an element `⊥` is `⊥`.

A field can have the element `⊥` at some positions. The other elements are not affected, and the result of the program is only undefined if it depends on one that is `⊥`. An iterator at the position `✗` is not `⊥`.

## Expressions

<a id="rule-gtir-sem-name"></a>

**gtir-sem-name.** `⟦x⟧ρ = ρ(x)`. A name refers to the innermost declaration around its use in the text of the program. This includes names in a stencil that are declared outside of it, such as a parameter of the program. A name without a declaration is a builtin.

<a id="rule-gtir-sem-call"></a>

**gtir-sem-call.** The parameters get the values of the arguments. The body of a function is evaluated where the function was written, not where it is called:

```text
⟦λ(x₁, ..., xₙ) → e⟧ρ = the function (v₁, ..., vₙ) ↦ ⟦e⟧ρ[x₁ ↦ v₁, ..., xₙ ↦ vₙ]
⟦g(e₁, ..., eₙ)⟧ρ     = ⟦g⟧ρ(⟦e₁⟧ρ, ..., ⟦eₙ⟧ρ)
```

A function definition `f = λ(x̄) → e` gives the name `f` to the value of the lambda.

<a id="rule-gtir-sem-if"></a>

**gtir-sem-if.** The branch that is not selected is not evaluated, so it can be `⊥`:

```text
⟦if c then a else b⟧ρ = ⟦a⟧ρ if ⟦c⟧ρ is True,  ⟦b⟧ρ if ⟦c⟧ρ is False,  ⊥ if ⟦c⟧ρ is ⊥
```

<a id="rule-gtir-sem-tuple"></a>

**gtir-sem-tuple.** `make_tuple(v₁, ..., vₙ)` is the tuple of its arguments, and `tuple_get(i, t)` is the element `i` of `t`, counted from 0. A field operator whose stencil gives tuples is a tuple of fields.

<a id="rule-gtir-sem-map-tuple"></a>

**gtir-sem-map-tuple.** `map_tuple(g)({v₁, ..., vₙ})` is `{g(v₁), ..., g(vₙ)}`. `tree_map_tuple(g)` does the same, but applies itself instead of `g` to the elements that are tuples.

## Domains

<a id="rule-gtir-sem-domain"></a>

**gtir-sem-domain.** A range `[a, b[` contains the integers `i` with `a ≤ i < b`, and none if `b ≤ a`. A domain is the product of its ranges:

```text
⟦c⟨ A₁: [a₁, b₁[, ..., Aₙ: [aₙ, bₙ[ ⟩⟧ = { p with the dimensions A₁, ..., Aₙ | aᵢ ≤ p(Aᵢ) < bᵢ for all i }
```

`cartesian_domain` and `unstructured_domain` do not differ in this. Assigning on an empty domain does nothing. The result of an assignment on a domain with infinitely many positions is undefined.

<a id="rule-gtir-sem-domain-set"></a>

**gtir-sem-domain-set.** A comparison between a dimension and a number is the set of the positions whose coordinate satisfies it. The number can also be the first operand. `and_` is the intersection and `or_` the union of two sets, where a position has the dimensions of both:

```text
⟦A < n⟧ = { p | p(A) < n }
⟦D₁ ∧ D₂⟧ = { p | p|D̄₁ ∈ D₁ and p|D̄₂ ∈ D₂ },  where D̄₁ and D̄₂ are the dimensions of D₁ and D₂
```

Such a set serves as the condition of `concat_where`.

<a id="rule-gtir-sem-domain-range"></a>

**gtir-sem-domain-range.** `get_domain_range(f, A)` is `{a, b}` if `[a, b[` is the range of `A` in the domain of `f`. It is `⊥` if the field has no domain ([gtir-sem-as-fieldop-no-domain](#rule-gtir-sem-as-fieldop-no-domain)) or the range is not bounded.

## Iterators

<a id="rule-gtir-sem-field"></a>

**gtir-sem-field.** `f(p)` is `⊥` if `p` is not in the domain of `f`. The domain of a parameter comes with the argument that the program is called with, and does not need to start at 0. The domain of a temporary or a field operator is given in the program.

<a id="rule-gtir-sem-shift"></a>

**gtir-sem-shift.** A shift moves the position and does not read anything. Several offsets apply from left to right, and `✗` stays `✗`:

```text
shift(o₁, i₁, ..., oₙ, iₙ)(f, p) = (f, move(oₙ, iₙ, ... move(o₁, i₁, p)))    with move(o, i, ✗) = ✗
```

<a id="rule-gtir-sem-shift-cartesian"></a>

**gtir-sem-shift-cartesian.** The offset `A → B` moves from the dimension `A` to `B`, which can be the same:

```text
move(A → B, i, p) = (p \ A)[B ↦ p(A) + i]
```

If `B` is the staggered counterpart of `A`, the coordinates follow the convention of [ADR 0026](../../ADRs/next/0026-Staggered_Dimensions.md): the staggered position with the coordinate `i` is half a cell below the position `i`.

<a id="rule-gtir-sem-shift-neighbor"></a>

**gtir-sem-shift-neighbor.** The offset `oₒ` stands for a table `T` with the neighbors of the positions on `A`, which are on `B`. An entry of the table can say that a neighbor is missing:

```text
move(oₒ, i, p) = (p \ A)[B ↦ T(p(A), i)],  or ✗ if this neighbor is missing
```

The result is `⊥` if the table has no row `p(A)` or no column `i`.

<a id="rule-gtir-sem-deref"></a>

**gtir-sem-deref.** `deref(f, p) = f(p)`, and `deref(f, ✗) = ⊥`. For a tuple, `deref({f₁, ..., fₙ}, p) = {f₁(p), ..., fₙ(p)}`, which reads all elements.

<a id="rule-gtir-sem-can-deref"></a>

**gtir-sem-can-deref.** `can_deref(f, p)` is `True` if `p ≠ ✗`. It says nothing about the domain of `f`: `deref` can be `⊥` although `can_deref` is `True`.

<a id="rule-gtir-sem-lift"></a>

**gtir-sem-lift.** `lift(s)(x₁, ..., xₙ)` is an iterator that applies the stencil `s` when it is dereferenced. A shift moves the arguments:

```text
shift(ō)(lift(s)(x₁, ..., xₙ))  = lift(s)(shift(ō)(x₁), ..., shift(ō)(xₙ))
can_deref(lift(s)(x₁, ..., xₙ)) = can_deref(x₁) and ... and can_deref(xₙ)
deref(lift(s)(x₁, ..., xₙ))     = s(x₁, ..., xₙ) if can_deref(lift(s)(x₁, ..., xₙ)),  ⊥ otherwise
```

The last line also holds if `s` does not read the argument whose position is invalid.

## Lists

<a id="rule-gtir-sem-neighbors"></a>

**gtir-sem-neighbors.** If the table of `oₒ` has `n` columns, `neighbors(oₒ, x)` is the list with the entries

```text
neighbors(oₒ, x)[i] = deref(shift(oₒ, i)(x)),  or missing if can_deref(shift(oₒ, i)(x)) is False    for 0 ≤ i < n
```

So index `i` always stands for the neighbor `i` of the table, also if an earlier one is missing.

<a id="rule-gtir-sem-list-field"></a>

**gtir-sem-list-field.** An argument of `as_fieldop` that is a field on `D̄ ∪ {L}`, where `L` is the local dimension of the offset `oₒ`, is a field on `D̄` with the elements

```text
f(p)[i] = f(p[L ↦ i]),  or missing if the neighbor i of p is missing in the table of oₒ
```

What the field stores for a missing neighbor has no influence. The result of `as_fieldop` can also be a field of lists, and keeps the missing entries.

<a id="rule-gtir-sem-list"></a>

**gtir-sem-list.** `list_get(i, l)` is the entry `l[i]`, and `⊥` if it is missing or `l` has no index `i`. `make_const_list(v)` is the constant list with the value `v`.

<a id="rule-gtir-sem-map-list"></a>

**gtir-sem-map-list.** `map_list(g)(l₁, ..., lₙ)` has the entry `g(l₁[i], ..., lₙ[i])` at each index `i`, and a missing one where the entries of the arguments are missing. The arguments that are not constant must have the same missing entries, and there must be at least one. Otherwise the result is `⊥`.

<a id="rule-gtir-sem-reduce"></a>

**gtir-sem-reduce.** `reduce(g, v)(l₁, ..., lₙ)` starts with `v` and combines the entries in the order of their indices. Missing entries are skipped, and the condition on the arguments is the same as for `map_list`:

```text
a₀ = v
aᵢ₊₁ = g(aᵢ, l₁[i], ..., lₙ[i]),  or aᵢ if the entries at i are missing
reduce(g, v)(l₁, ..., lₙ) = the last aᵢ
```

## Fields

<a id="rule-gtir-sem-as-fieldop"></a>

**gtir-sem-as-fieldop.** The value is a field on the domain `D`. Its elements are independent of each other:

```text
as_fieldop(s, D)(f₁, ..., fₙ)(p) = s((f₁, p), ..., (fₙ, p))    for p ∈ D
```

By [gtir-sem-field](#rule-gtir-sem-field), reading it outside `D` gives `⊥`. An implementation can compute more or fewer elements, because this changes no defined result.

<a id="rule-gtir-sem-as-fieldop-argument"></a>

**gtir-sem-as-fieldop-argument.** If the field `f` is defined on the dimensions `D̄` and the position has more, the others do not matter: `f(p) = f(p|D̄)`. A scalar is the same at every position.

<a id="rule-gtir-sem-as-fieldop-no-domain"></a>

**gtir-sem-as-fieldop-no-domain.** `as_fieldop(s)` has an element at every position, by the same equation as for a given `D`. The element is `⊥` where the stencil reads outside the domain of an argument.

<a id="rule-gtir-sem-broadcast"></a>

**gtir-sem-broadcast.** `broadcast(f, {A₁, ..., Aₙ})` has at every position the element `f(p|D̄)`, where `D̄` are the dimensions of `f`, or the value `f` if it is a scalar.

<a id="rule-gtir-sem-index"></a>

**gtir-sem-index.** `index(A)(p) = p(A)` at every position.

<a id="rule-gtir-sem-concat-where"></a>

**gtir-sem-concat-where.** `concat_where(D, f, g)` has an element at every position, and reads only the selected field:

```text
concat_where(D, f, g)(p) = f(p) if p|D̄ ∈ D,  g(p) otherwise    where D̄ are the dimensions of D
```

If `f` and `g` are tuples, this holds for each pair of elements.

<a id="rule-gtir-sem-scan"></a>

**gtir-sem-scan.** `as_fieldop(scan(g, forward, v, K))(f₁, ..., fₙ)` computes each column along `K` on its own. A state `aₖ` goes from one level `k` to the next, and it is also the element at that level. With `k₀` the first level and `pₖ = p[K ↦ k]`:

```text
aₖ₀ = g(v, (f₁, pₖ₀), ..., (fₙ, pₖ₀))
aₖ  = g(aₖ₋₁, (f₁, pₖ), ..., (fₙ, pₖ))    for k > k₀
```

If `forward` is `False`, `k₀` is the last level, and the state goes from `k + 1` to `k`. If `aₖ` is `⊥`, so are all states after it. Which level is the first one is the subject of the next two rules.

<a id="rule-gtir-sem-demand"></a>

**gtir-sem-demand.** The _demand_ for a field operator is a set of products of ranges at which a statement can read it. It follows from the text of the program, the domains and the neighbor tables, but not from the elements of fields:

- An assignment `t @ D ← e` demands `e` on `D`.
- If `as_fieldop(s, ...)(f₁, ..., fₙ)` is demanded on `R`, then `fᵢ` is demanded on `R` moved by the shifts of each place in `s` that dereferences the iterator `i`. All places count, also those in a branch of `if_` that is not selected. `neighbors` counts as a shift by every index.
- If `concat_where(D, f, g)` is demanded on `R`, then `f` is demanded on `R ∩ D` and `g` on `R` without `D`.
- If a tuple, or an `if_` between fields, is demanded, so is each element or branch.
- If a name is demanded, so is the value it stands for. The demands of all uses of one name count together. An expression that is written twice has two separate demands.

A shift by a Cartesian offset moves the range by the index if this is a literal. The range is unbounded for another index, and for the dimension that a connectivity leads to. An explicit domain does not change the demand.

<a id="rule-gtir-sem-scan-start"></a>

**gtir-sem-scan-start.** The first level `k₀` of a `scan` is the lowest start of the ranges on `K` in its demand, or the highest level in them if `forward` is `False`. It is the same for all columns, and for all elements of a tuple. The elements of the `scan` are `⊥` if

- the level is not bounded,
- a range of the demand that has no positions would give another level, or
- the `scan` has an explicit domain, and this starts at another level.

Every other field operator has the same elements for each domain that is large enough. For a `scan` this is not so. In the first program below the `scan` starts at level 1, because of the shift. In the second one there are two, and the first of them starts at level 2:

```text
out @ c⟨ KDimᵥ: [2, 4[ ⟩ ← (λ(s) → f(s, below(s)))(as_fieldop(scan(g, True, 0, KDimᵥ))(a));
out @ c⟨ KDimᵥ: [2, 4[ ⟩ ← f(as_fieldop(scan(g, True, 0, KDimᵥ))(a), below(as_fieldop(scan(g, True, 0, KDimᵥ))(a)));
```

Here `below(s)` reads `s` one level below.

## Programs

<a id="rule-gtir-sem-program"></a>

**gtir-sem-program.** A program runs its statements in order. Parameters that are fields are references to the memory of the caller, and the result of the program is what it leaves in them. Two parameters can share an element. If the program assigns it through one of them, it can access it through the other one only in the same statement, and only by reading it for the same position, as in [gtir-sem-set-at-overlap](#rule-gtir-sem-set-at-overlap). Otherwise the result is undefined.

<a id="rule-gtir-sem-temporary"></a>

**gtir-sem-temporary.** The domains of the temporaries are computed before the first statement. An element of a temporary is `⊥` until it is assigned. The same holds for a parameter of which the caller did not initialize an element.

<a id="rule-gtir-sem-set-at"></a>

**gtir-sem-set-at.** `t @ D ← e` assigns the element `⟦e⟧ρ(p)` to `t` at each position `p` in `D`. The other elements of `t` stay as they were. The result is undefined if an element is `⊥` or `D` is not contained in the domain of `t`.

<a id="rule-gtir-sem-set-at-tuple"></a>

**gtir-sem-set-at-tuple.** An assignment to a tuple assigns each element of the value to the element of the target, on its own domain. A single domain holds for all elements.

<a id="rule-gtir-sem-set-at-overlap"></a>

**gtir-sem-set-at-overlap.** An assignment can read elements that it also assigns, and gets their values from before the statement. But for the element at `p` it can read such an element, of any of the targets, only at the same position `p`. Otherwise the result is undefined. For a `scan`, the reads that count at `p` are those of the function at the level of `p`. What the state brings from other levels does not count.

So `{a, b} ← {b, a}` exchanges two fields, and `a[i] ← a[i - 1]` is undefined. An implementation that computes a statement position by position does not need to copy a field.

<a id="rule-gtir-sem-if-stmt"></a>

**gtir-sem-if-stmt.** `if (c) { s̄₁ } else { s̄₂ }` evaluates `c` and then runs the statements `s̄₁` if it is `True` and `s̄₂` otherwise.
