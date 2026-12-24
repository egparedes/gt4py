# Definition of GTIR

GTIR is the intermediate representation between the frontend and the backends of `gt4py.next`. These pages define which programs are valid and what a valid program computes. They describe the language, not a particular implementation of it: the classes in `iterator/ir.py` are its abstract syntax, and the parser, the type inference, the passes and the backends are implementations that can conform or not.

[ADR XXXG](../../ADRs/next/XXXG-GTIR_Definition.md) records why the definition exists and how it settles the cases on which implementations disagree.

## Pages

- [Syntax](syntax.md): the abstract grammar, the text form and the scope of names.
- [Types](types.md): which programs are well typed, and the type of each expression.
- [Semantics](semantics.md): what a program computes, and which parts of the language a backend supports.
- [Scalar operations](scalars.md): the values of arithmetic, mathematical functions, comparisons and casts.

## Rules and cases

Every rule has an id, which is a link target, and cases that show it. A case is a file in `tests/next_tests/gtir_reference/<chapter>`, with a header and GTIR text:

```text
# rule: gtir-syn-precedence
# expect: accept
# same: lift(f(x))

↑f(x)
```

A case of the types chapter also declares the types of its parameters (`params`) and connectivities (`offsets`). If it has a `type`, it is a single expression of that type, and the suite makes a program of it.

A case of the last two chapters also has data: the arguments (`input`), the neighbor tables (`tables`), and the parameters that the program changes with their values after the run (`output`):

```text
# rule: gtir-sem-shift-neighbor
# expect: accept
# params: a: [Edgeₕ] f64
# offsets: V2E: Vertexₕ × V2Eₗ[2] → Edgeₕ
# type: [Vertexₕ] f64
# input: a = [1.0, 2.0, 4.0]
# tables: V2E = [[0, 1], [1, 2], [2, 0]]
# output: out = [2.0, 4.0, 1.0]

as_fieldop(λ(i) → ·⟪V2Eₒ, 1⟫(i), u⟨ Vertexₕ: [0, 3[ ⟩)(a)
```

The expected values are written by hand. The reference interpreter has to give the same values. A result that is not exact has a `tolerance`, a relative error. `shared: b = a` says that the parameter `b` has the same memory as `a`. `reason` names the rule that makes a result undefined, if it is another one than the case shows.

`expect` is the verdict on the program:

- `accept`: the program is valid;
- `reject`: the program is invalid;
- `undefined`: the program is valid, but nothing is required of its result.

An implementation that fails on a case has an entry in `deviations.toml`, with a reference to the defect and the way in which it fails. The test of that case is a strict expected failure, so the entry has to be removed when the defect is fixed.

The backends run the cases that expect `accept`. The others run on the reference interpreter only, because a compiled program with an undefined result can end the process. The fields that a backend gets are parts of larger arrays, and the test fails if the program changes an element around them.

### Checks of the passes

A pass must not change what a program computes. `test_gtir_reference_passes.py` runs the passes of the backends on the cases that expect `accept`. After each pass that changes the program, it checks the types of the new program and runs it on the reference interpreter. So a failure names the pass that causes it. Each pass of the pass manager has a case that it changes.

The domain inference gives a domain to every `as_fieldop`. The passes after it do not infer the domains again, so for them these two things hold, which are not true of programs in general:

- The explicit domain of a `scan` says where it starts, instead of [gtir-sem-scan-start](semantics.md#rule-gtir-sem-scan-start). For example, `concat_where` becomes an `if_` in a stencil. By [gtir-sem-demand](semantics.md#rule-gtir-sem-demand) both of its branches then count, which would give an earlier start.
- The statements run in order, also if two parameters share memory. A pass can split a statement that reads a field and assigns it under another name.

### Random programs

`test_gtir_reference_random.py` generates well-typed programs with `hypothesis` and compares every implementation with the reference interpreter. It also checks the text form and the inferred types. The generator is in `random_programs.py`. A failure prints the program as the text of a case. Correct behavior of the interpreter is not checked here, so a finding needs a case with a result that was worked out by hand.

- The programs have a domain of one or two dimensions, on a Cartesian grid or a small mesh. They consist of up to three assignments of field operators, scans, `concat_where`, `if_`, tuples, neighbor reductions, lifts, `let` and at most one function.
- They do not have: explicit domains of field operators, temporaries, parameters that share memory, tuples assigned on different domains, a statement that reads its own target, `power` and the mathematical functions, types other than `int32`, `float64` and `bool`, and a parameter with the name of a binding in the program. Cases cover these.
- `EXCLUSIONS` lists the constructs that are left out for an implementation because of a known defect. A test checks that a deviation is still recorded for each of them. So a correction of a defect also brings the construct back into the random programs.
- If a program has a construct that an implementation does not claim, an exception is not a failure. The exception can still come from another defect, so a search should look at these programs too.

The tests run the same few programs each time. To search for defects on new programs:

```bash
GTIR_RANDOM_PROGRAMS=500 uv run pytest tests/next_tests/unit_tests/iterator_tests/test_gtir_reference_random.py
```

The rule tables of these pages are generated from `tables.toml`. After a change of it, run:

```bash
./scripts/run reference-suite generate
```

A row marked "pending decision" states the choice that the cases assume until the question named in `tables.toml` is answered.

## All rules

<!-- generated: rules-all -->

| Rule                                                                             | Chapter   |
| -------------------------------------------------------------------------------- | --------- |
| [gtir-syn-tokens](syntax.md#rule-gtir-syn-tokens)                                | syntax    |
| [gtir-syn-literal](syntax.md#rule-gtir-syn-literal)                              | syntax    |
| [gtir-syn-literal-typed](syntax.md#rule-gtir-syn-literal-typed)                  | syntax    |
| [gtir-syn-infinity](syntax.md#rule-gtir-syn-infinity)                            | syntax    |
| [gtir-syn-dimension](syntax.md#rule-gtir-syn-dimension)                          | syntax    |
| [gtir-syn-offset](syntax.md#rule-gtir-syn-offset)                                | syntax    |
| [gtir-syn-call](syntax.md#rule-gtir-syn-call)                                    | syntax    |
| [gtir-syn-lambda](syntax.md#rule-gtir-syn-lambda)                                | syntax    |
| [gtir-syn-operator](syntax.md#rule-gtir-syn-operator)                            | syntax    |
| [gtir-syn-precedence](syntax.md#rule-gtir-syn-precedence)                        | syntax    |
| [gtir-syn-if](syntax.md#rule-gtir-syn-if)                                        | syntax    |
| [gtir-syn-bracket](syntax.md#rule-gtir-syn-bracket)                              | syntax    |
| [gtir-syn-program](syntax.md#rule-gtir-syn-program)                              | syntax    |
| [gtir-syn-function](syntax.md#rule-gtir-syn-function)                            | syntax    |
| [gtir-syn-temporary](syntax.md#rule-gtir-syn-temporary)                          | syntax    |
| [gtir-syn-set-at](syntax.md#rule-gtir-syn-set-at)                                | syntax    |
| [gtir-syn-if-stmt](syntax.md#rule-gtir-syn-if-stmt)                              | syntax    |
| [gtir-syn-scope](syntax.md#rule-gtir-syn-scope)                                  | syntax    |
| [gtir-syn-unique](syntax.md#rule-gtir-syn-unique)                                | syntax    |
| [gtir-type-param](types.md#rule-gtir-type-param)                                 | types     |
| [gtir-type-dims](types.md#rule-gtir-type-dims)                                   | types     |
| [gtir-type-function](types.md#rule-gtir-type-function)                           | types     |
| [gtir-type-call](types.md#rule-gtir-type-call)                                   | types     |
| [gtir-type-temporary](types.md#rule-gtir-type-temporary)                         | types     |
| [gtir-type-set-at](types.md#rule-gtir-type-set-at)                               | types     |
| [gtir-type-if-stmt](types.md#rule-gtir-type-if-stmt)                             | types     |
| [gtir-type-arith](types.md#rule-gtir-type-arith)                                 | types     |
| [gtir-type-math](types.md#rule-gtir-type-math)                                   | types     |
| [gtir-type-power](types.md#rule-gtir-type-power)                                 | types     |
| [gtir-type-compare](types.md#rule-gtir-type-compare)                             | types     |
| [gtir-type-logic](types.md#rule-gtir-type-logic)                                 | types     |
| [gtir-type-cast](types.md#rule-gtir-type-cast)                                   | types     |
| [gtir-type-if](types.md#rule-gtir-type-if)                                       | types     |
| [gtir-type-tuple](types.md#rule-gtir-type-tuple)                                 | types     |
| [gtir-type-tuple-get](types.md#rule-gtir-type-tuple-get)                         | types     |
| [gtir-type-map-tuple](types.md#rule-gtir-type-map-tuple)                         | types     |
| [gtir-type-range](types.md#rule-gtir-type-range)                                 | types     |
| [gtir-type-domain](types.md#rule-gtir-type-domain)                               | types     |
| [gtir-type-domain-set](types.md#rule-gtir-type-domain-set)                       | types     |
| [gtir-type-domain-range](types.md#rule-gtir-type-domain-range)                   | types     |
| [gtir-type-offset](types.md#rule-gtir-type-offset)                               | types     |
| [gtir-type-shift](types.md#rule-gtir-type-shift)                                 | types     |
| [gtir-type-deref](types.md#rule-gtir-type-deref)                                 | types     |
| [gtir-type-can-deref](types.md#rule-gtir-type-can-deref)                         | types     |
| [gtir-type-lift](types.md#rule-gtir-type-lift)                                   | types     |
| [gtir-type-neighbors](types.md#rule-gtir-type-neighbors)                         | types     |
| [gtir-type-list](types.md#rule-gtir-type-list)                                   | types     |
| [gtir-type-map-list](types.md#rule-gtir-type-map-list)                           | types     |
| [gtir-type-reduce](types.md#rule-gtir-type-reduce)                               | types     |
| [gtir-type-as-fieldop](types.md#rule-gtir-type-as-fieldop)                       | types     |
| [gtir-type-as-fieldop-domain](types.md#rule-gtir-type-as-fieldop-domain)         | types     |
| [gtir-type-scan](types.md#rule-gtir-type-scan)                                   | types     |
| [gtir-type-broadcast](types.md#rule-gtir-type-broadcast)                         | types     |
| [gtir-type-index](types.md#rule-gtir-type-index)                                 | types     |
| [gtir-type-concat-where](types.md#rule-gtir-type-concat-where)                   | types     |
| [gtir-sem-strict](semantics.md#rule-gtir-sem-strict)                             | semantics |
| [gtir-sem-name](semantics.md#rule-gtir-sem-name)                                 | semantics |
| [gtir-sem-call](semantics.md#rule-gtir-sem-call)                                 | semantics |
| [gtir-sem-if](semantics.md#rule-gtir-sem-if)                                     | semantics |
| [gtir-sem-tuple](semantics.md#rule-gtir-sem-tuple)                               | semantics |
| [gtir-sem-map-tuple](semantics.md#rule-gtir-sem-map-tuple)                       | semantics |
| [gtir-sem-domain](semantics.md#rule-gtir-sem-domain)                             | semantics |
| [gtir-sem-domain-set](semantics.md#rule-gtir-sem-domain-set)                     | semantics |
| [gtir-sem-domain-range](semantics.md#rule-gtir-sem-domain-range)                 | semantics |
| [gtir-sem-field](semantics.md#rule-gtir-sem-field)                               | semantics |
| [gtir-sem-shift](semantics.md#rule-gtir-sem-shift)                               | semantics |
| [gtir-sem-shift-cartesian](semantics.md#rule-gtir-sem-shift-cartesian)           | semantics |
| [gtir-sem-shift-neighbor](semantics.md#rule-gtir-sem-shift-neighbor)             | semantics |
| [gtir-sem-deref](semantics.md#rule-gtir-sem-deref)                               | semantics |
| [gtir-sem-can-deref](semantics.md#rule-gtir-sem-can-deref)                       | semantics |
| [gtir-sem-lift](semantics.md#rule-gtir-sem-lift)                                 | semantics |
| [gtir-sem-neighbors](semantics.md#rule-gtir-sem-neighbors)                       | semantics |
| [gtir-sem-list-field](semantics.md#rule-gtir-sem-list-field)                     | semantics |
| [gtir-sem-list](semantics.md#rule-gtir-sem-list)                                 | semantics |
| [gtir-sem-map-list](semantics.md#rule-gtir-sem-map-list)                         | semantics |
| [gtir-sem-reduce](semantics.md#rule-gtir-sem-reduce)                             | semantics |
| [gtir-sem-as-fieldop](semantics.md#rule-gtir-sem-as-fieldop)                     | semantics |
| [gtir-sem-as-fieldop-argument](semantics.md#rule-gtir-sem-as-fieldop-argument)   | semantics |
| [gtir-sem-as-fieldop-no-domain](semantics.md#rule-gtir-sem-as-fieldop-no-domain) | semantics |
| [gtir-sem-broadcast](semantics.md#rule-gtir-sem-broadcast)                       | semantics |
| [gtir-sem-index](semantics.md#rule-gtir-sem-index)                               | semantics |
| [gtir-sem-concat-where](semantics.md#rule-gtir-sem-concat-where)                 | semantics |
| [gtir-sem-scan](semantics.md#rule-gtir-sem-scan)                                 | semantics |
| [gtir-sem-demand](semantics.md#rule-gtir-sem-demand)                             | semantics |
| [gtir-sem-scan-start](semantics.md#rule-gtir-sem-scan-start)                     | semantics |
| [gtir-sem-program](semantics.md#rule-gtir-sem-program)                           | semantics |
| [gtir-sem-temporary](semantics.md#rule-gtir-sem-temporary)                       | semantics |
| [gtir-sem-set-at](semantics.md#rule-gtir-sem-set-at)                             | semantics |
| [gtir-sem-set-at-tuple](semantics.md#rule-gtir-sem-set-at-tuple)                 | semantics |
| [gtir-sem-set-at-overlap](semantics.md#rule-gtir-sem-set-at-overlap)             | semantics |
| [gtir-sem-if-stmt](semantics.md#rule-gtir-sem-if-stmt)                           | semantics |
| [gtir-scalar-literal](scalars.md#rule-gtir-scalar-literal)                       | scalars   |
| [gtir-scalar-integer](scalars.md#rule-gtir-scalar-integer)                       | scalars   |
| [gtir-scalar-float](scalars.md#rule-gtir-scalar-float)                           | scalars   |
| [gtir-scalar-divides](scalars.md#rule-gtir-scalar-divides)                       | scalars   |
| [gtir-scalar-floordiv](scalars.md#rule-gtir-scalar-floordiv)                     | scalars   |
| [gtir-scalar-mod](scalars.md#rule-gtir-scalar-mod)                               | scalars   |
| [gtir-scalar-fmod](scalars.md#rule-gtir-scalar-fmod)                             | scalars   |
| [gtir-scalar-infinity](scalars.md#rule-gtir-scalar-infinity)                     | scalars   |
| [gtir-scalar-minimum](scalars.md#rule-gtir-scalar-minimum)                       | scalars   |
| [gtir-scalar-power](scalars.md#rule-gtir-scalar-power)                           | scalars   |
| [gtir-scalar-math](scalars.md#rule-gtir-scalar-math)                             | scalars   |
| [gtir-scalar-rounding](scalars.md#rule-gtir-scalar-rounding)                     | scalars   |
| [gtir-scalar-predicates](scalars.md#rule-gtir-scalar-predicates)                 | scalars   |
| [gtir-scalar-compare](scalars.md#rule-gtir-scalar-compare)                       | scalars   |
| [gtir-scalar-logic](scalars.md#rule-gtir-scalar-logic)                           | scalars   |
| [gtir-scalar-cast](scalars.md#rule-gtir-scalar-cast)                             | scalars   |

<!-- end generated: rules-all -->
