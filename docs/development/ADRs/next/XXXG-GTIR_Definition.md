---
tags: [iterator, ir, semantics, testing]
---

# A Definition of GTIR

- **Status**: valid
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-23
- **Updated**: 2026-12-24

GTIR, the IR between the frontend and the backends of `gt4py.next`, has no definition outside the code, and its implementations disagree on programs that all of them accept. We decided to write a definition of its syntax, typing and semantics, with a slow reference interpreter and a conformance suite that any implementation can run. Where implementations disagree, the definition picks one behavior and the suite records the others as known deviations.

## Context

`iterator/ir.py` says which programs can be written, `iterator/type_system` says part of which ones are valid, and each backend decides what a program computes. There are three executors: iterator embedded (the `roundtrip` and `gtir` backends), `gtfn` and DaCe. Most of their configurations also share one pass pipeline, so agreement between backends is weak evidence for a rule.

Small programs run on all CPU backends showed, among others, these differences:

| Program                                                                 | Results                                                                   | Decision |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------- | -------- |
| `scan` with an explicit domain `[0, 4[`, of which only `[2, 4[` is read | starts at 0 on iterator embedded without transforms, at 2 everywhere else | 1        |
| `a[i] ← a[i - 1]`                                                       | shifted on iterator embedded, unchanged on DaCe, a data race on `gtfn`    | 2        |
| first element of a neighbor list whose first neighbor is a skip value   | the first valid neighbor, an error, or an arbitrary value                 | 3        |
| `x > 0 ∧ 10 / x > 4` where the integer `x` is 0                         | `False`, but the process dies with `SIGFPE` on DaCe                       | 4        |
| `(-7 / 2) × 2` on `int32`                                               | `-7` on iterator embedded, `-6` on `gtfn` and DaCe                        | 5        |

## Decision

### Form

- **One language with profiles.** The definition covers all of `ir.py` and all builtins. The frontend, the passes and the code generators use different parts of the language: programs from the frontend have no explicit `as_fieldop` domains, and `gtfn` without transforms has no `neighbors` or `reduce`. A _profile_ names such a part, and an implementation claims the profiles it supports.
- **Notation.** Grammar, typing rules and a denotational semantics, in mathematical notation with prose. Every rule has a stable id. We do not mechanize the definition in a proof assistant.
- **Reference interpreter.** It lives in the test tree, follows the rules one by one, and shares no code with the existing execution paths. Expected values in cases are written by hand; the interpreter is checked against them, not the other way round.
- **Cases as data.** A case is GTIR text with types, inputs and expected outputs. An implementation, also one outside this repository, needs one function to run them.
- **Verdicts.** A program is accepted, rejected, or accepted with an _undefined_ result, on which nothing is required.

### Behavior where implementations disagree

The first five decisions shape the semantics.

1. **A `scan` whose explicit domain starts at another level than its consumer reads is undefined.** A `scan` without a domain, the form that the frontend emits, starts at the first level that is read. Domain inference replaces explicit domains by default, so a binding explicit domain would make the pipelines wrong today. It can still be adopted later without changing any program that is defined now.
2. **An assignment may read its target only at the point it writes.** `a[i] ← a[i] + 1` and `{a, b} ← {b, a}` are defined. If the value at a point depends on another point that the statement writes, the program is undefined. Defining it as "evaluate, then write" would oblige every backend to detect overlap and copy. In the `ffront` integration tests, 5 of 527 recorded programs read their target, all at the same point.
3. **Neighbor lists are positional.** Element `i` is neighbor `i`, as in `shift`. Reading a skipped neighbor is undefined; `reduce` and `map_list` skip it.
4. **Only `if_` is lazy.** It evaluates the selected branch only. `and_` and `or_` evaluate both operands.
5. **`divides` on integers gives the operand type, truncated toward zero.** This is what the type rule and the compiled backends do.

The others are local:

06. A tuple target with fewer elements than the expression is rejected.
07. A scalar argument of `as_fieldop` is a field without dimensions, and a field can be read on a domain with more dimensions than it has.
08. Stencils, including the init of a `scan`, can refer to symbols of the enclosing scopes.
09. A range whose end is not after its start is empty, and assigning on an empty domain does nothing.
10. Backends are bound only on accepted programs. Rejecting invalid ones is the task of the type inference.
11. A parameter of a lambda, also the one of a `let`, can shadow a builtin. A parameter of the program, a function definition and a temporary cannot.
12. A literal has a value that its type contains: `300:i8` is invalid. A floating-point type contains every number, rounded to its nearest value.
13. If an argument of a call is undefined, so is the value of the call, also if the function does not use the argument. The only exception is the branch of `if_` that is not selected. Otherwise every implementation would have to prove that the argument is not needed. A field can have undefined elements that nothing reads.
14. Two parameters of a program can share memory. If the program assigns a shared element through one of them, it can access this element through another one only in the same statement, and only by reading it at the position that is assigned. Otherwise the result is undefined. This is the rule of decision 2 for a field with two names: the frontend passes a field twice if it is an argument and the `out` of a field operator. Between statements, a backend can assume that different parameters are different fields.
15. `map_list` and `reduce` combine only lists that have the same missing entries. The result for others is undefined, because the backends give different ones.
16. A lifted stencil is undefined at a position where one of its arguments has an invalid position, also if it does not read this argument. This follows from decision 13.
17. The level at which a `scan` without a domain starts follows from the text of the program, the domains and the neighbor tables. A use in a branch of `if_` counts also if the branch is not selected, as in the domain inference, and all uses of one name count together.
18. A `scan` is undefined if it has no first level, or if a range that has no positions would give it another one. The same holds if its first level is needed only for a value that the result does not use: an argument that the function does not read, a tuple element that is not taken, or a branch that a constant condition does not select. The existing backends remove such a use before they find the first level, but a backend does not have to. Decision 17 still holds for a branch that is not selected because of the values of the arguments.
19. The index of a shift is known if it is constant, that is, if it follows from literals only. It does not have to be a literal itself, because constant folding turns one into the other.
20. `lift` accepts a function without arguments. A pass and an existing test use this.
21. Decisions 1 and 14 are for programs as the frontend gives them to a backend. Between the passes that follow the domain inference, two things are defined that these decisions leave undefined. The explicit domain of a `scan` says where it starts, because these passes do not infer the domains again. Statements run in order, also if two parameters share memory.
22. The infinite bounds of a domain can be compared with numbers, because the passes write such comparisons when they replace `concat_where`.
23. The entries of a neighbor list can be lists or tuples, not only scalars. Existing tests use both.

## Consequences

- A backend developer can look up what a program means, and a disagreement between backends has an answer.
- A pass can be checked by comparing the reference results of a program before and after it.
- Decisions 4 and 5 leave work to the frontend: short-circuiting `and` and `or` have to be lowered to `if_`, and a true division of integers needs casts of the operands.
- Existing behavior that contradicts a rule becomes a tracked deviation. This ADR changes no code.
- The definition has to follow changes of the IR. The conformance suite fails if a node or a builtin has no rule.

## Alternatives considered

### Declare one backend the reference

- Good, because it needs no new code.
- Bad, because every executor has defects of its own in the table above, and none accepts the whole language as written.

### Leave every disagreement undefined

- Good, because all implementations conform immediately.
- Bad, because the frontend already relies on some of the behavior, for example on skipped neighbors in reductions, and an undefined result cannot be tested.

### Mechanize the definition in a proof assistant

- Good, because properties of passes could be proved.
- Bad, because few developers of GT4Py could read or maintain it. A mechanization can start from the written rules later.
