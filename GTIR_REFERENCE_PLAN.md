# A definition of GTIR and its conformance suite: plan

- **Status:** accepted by the author on 2026-12-23, including the recommendations for D1 to D12 (§6). Nothing in `src/` changes. Phases 1 to 3 are done and their questions are settled (decisions 11 to 18 of the ADR). Phase 4 is implemented: the passes are checked on every case (`gtir-definition-passes`), and random programs run on every implementation (`gtir-definition-random-programs`). Its changes of the definition wait for the author's decision, see §7.1. The PRs are in the fork, the defects in `gtir-issue-drafts/`.
- **Delivery:** native PR stacks in the fork `egparedes/gt4py`, reviewed there and not merged. One PR with the infrastructure shared with the DSL reference targets the fork's `main`; the two suites are separate stacks on its branch. No PR or issue is opened upstream until the author asks for it, at the end of the work. This plan, the probes and the issue drafts stay on a branch without a PR.
- **Base:** `main` at `5eb3fdc19` (2026-12-22).
- **Evidence:** the probes in `gtir-probes/` (programs, harness and `results.txt`), run on the CPU backends. Appendix A says how, and what was not run.
- **Related work:** the DSL reference in the workspace `next-dsl-reference-plan` (`DSL_REFERENCE_PLAN.md` there), called "the DSL reference" below. It is unmerged, and its decisions are not yet reviewed by the other maintainers.

## 1. Summary

GTIR has no definition outside the code. Its node classes (`iterator/ir.py`) say what can be written, the type inference says part of what is valid, and each backend decides what a program computes. The backends disagree on programs that all of them accept.

The plan is to write:

1. a **definition**: abstract and concrete syntax, typing rules, and a denotational semantics, with a stable id for each rule;
2. a **reference interpreter** that follows the semantics rule by rule and shares no code with the existing execution paths;
3. a **conformance suite** of textual GTIR cases with data, run on any implementation through a small adapter.

Three findings shape the plan:

- **Where a `scan` starts depends on who reads it.** A scan without a domain, the only form the frontend emits, starts at the first level its consumer reads. An explicit domain does not change that: every configuration replaces it except embedded without transforms (F1).
- **There is no single GTIR in use.** The frontend and the backends' code generators consume different forms of it. The definition needs named profiles that follow the pipeline stages (§2.2).
- **Agreement between backends is weak evidence.** The seven configurations probed are three executors, and most of them share one pass pipeline (§2.1).

The twelve decisions of §6 are settled as recommended. D1 to D5 decide the shape of the semantics; the others are local.

### 1.1 Already accepted by the author

- One language that covers everything in `ir.py` and `BUILTINS`, with named subsets an implementation can claim.
- Where implementations disagree, the definition picks one behaviour and records the others as deviations.
- Grammar, typing rules and denotational semantics in mathematical notation with prose. No mechanisation in a proof assistant.
- A slow reference interpreter in the test tree. Hand-written expected values stay the ground truth.
- Cases as data, usable by implementations outside this repository.
- The definition is internal documentation, under `docs/development/next/`.
- First adapters on CPU: roundtrip, `gtir`, `gtfn`, DaCe. Embedded field execution is out, because it does not go through GTIR.

## 2. What GTIR is today

### 2.1 Three executors, two pass pipelines

| Executor                                                             | Configurations probed      | Passes run before it                                                |
| -------------------------------------------------------------------- | -------------------------- | ------------------------------------------------------------------- |
| Iterator embedded (`iterator/embedded.py`), through generated Python | `roundtrip`                | `apply_common_transforms`                                           |
|                                                                      | `gtir`                     | `apply_fieldview_transforms`                                        |
|                                                                      | `roundtrip`, no transforms | none                                                                |
| `gtfn` C++                                                           | `gtfn`                     | `apply_common_transforms`, with temporaries and unrolled reductions |
|                                                                      | `gtfn`, no transforms      | none                                                                |
| DaCe                                                                 | `dace`, `dace_noopt`       | `apply_fieldview_transforms`                                        |

Both pipelines run the same domain inference. Only the two configurations without transforms show what an executor does with the program as written, and neither accepts the whole language.

### 2.2 The language has stages

The programs that reach the `roundtrip` backend were recorded while the `ffront` integration tests ran: 527 programs from 455 tests. Each was then passed through the `gtfn` pipeline. The table counts programs that contain a construct.

| Construct                      | Emitted by the frontend | After the `gtfn` passes |
| ------------------------------ | ----------------------- | ----------------------- |
| `as_fieldop` without a domain  | 398                     | 0                       |
| `as_fieldop` with a domain     | 0                       | 470                     |
| `concat_where`                 | 84                      | 0                       |
| `broadcast`                    | 28                      | 0                       |
| `neighbors` / `reduce`         | 75 / 74                 | 0 / 0                   |
| `map_list` / `make_const_list` | 21 / 24                 | 0 / 0                   |
| `scan`                         | 38                      | 38                      |
| `can_deref`                    | 0                       | 35                      |
| `index`                        | 0                       | 82                      |
| `Temporary`                    | 0                       | 112                     |
| `IfStmt`                       | 0                       | 35                      |

- The frontend tests never emit `lift`, `can_deref`, `index`, `map_tuple` or `tree_map_tuple`. Only hand-written programs use `lift`.
- Every `reduce` the frontend tests emit applies a builtin, never a lambda.
- `gtfn` with transforms cannot take `IfStmt` as input, although its own passes produce it (`global_tmps.py:346` asserts that each statement is a `SetAt`).

### 2.3 What the existing definitions leave out

- **Concrete syntax.** `pretty_parser.py` cannot express parameter types, so a program's text is not a complete program. The grammar still has `fencil_definition` and `stencil_closure`, whose nodes no longer exist.
- **Typing.** `type_system/` is the closest thing to a specification. It rejects with bare `assert`s, so an ill-typed program gives an `AssertionError`, often without a message, or passes under `python -O`. Some checks are switched off with a comment, for example equal branch types of `if_`.
- **Semantics.** `iterator/README.md` and `ARCHITECTURE.md` describe closures and fencils, which are gone.
- **Tests.** About 430 test functions take GTIR directly (`iterator_tests` in the unit, feature and multi-feature trees). They check single passes, printing, typing and some programs. I counted them but did not review them one by one; phase 4 does.

## 3. Where implementations disagree

"Embedded" is iterator embedded in all its configurations unless one is named. Every row is in `gtir-probes/results.txt`, except where another file is named.

| #   | Program                                                                           | Results                                                                                                                                                                                                          | Decision             |
| --- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| F1  | `scan` with explicit domain `[0, 4[`, of which only `[2, 4[` is demanded          | `[6, 10]` on embedded without transforms: the scan starts at 0. `[3, 7]` on every other configuration, `gtfn` without transforms included: it starts at 2                                                        | D1                   |
| F2  | `as_fieldop` with a domain narrower than the `SetAt` that writes it               | silently widened with a pipeline and on `gtfn` without one; out-of-bounds error on embedded without transforms                                                                                                   | D1                   |
| F3  | `a[i] ← a[i - 1]`                                                                 | embedded `[9, 1, 2, 3]`; DaCe leaves `a` unchanged; **`gtfn` is a data race**: 7 different results in 300 runs with four threads, one with a single thread (`overlap_race.txt`)                                  | D2                   |
| F4  | `{a, b} ← {b, a}` at the same point                                               | swapped, except DaCe: `AssertionError`                                                                                                                                                                           | D2                   |
| F5  | `list_get(0, neighbors(…))` where neighbour 0 is a skip value                     | the first *valid* neighbour on `gtir` and embedded without transforms; error on `roundtrip`; an arbitrary value on `gtfn`, NaN on `dace_noopt`. `dace` fails on any `list_get` of `neighbors`, skip value or not | D3                   |
| F6  | `10 / x > 4` as the right operand of `and_`, guarded by `x > 0`, with an `x` of 0 | DaCe dies with `SIGFPE`; the others return the guarded result                                                                                                                                                    | D4                   |
| F7  | `(-7 / 2) × 2` on `int32`                                                         | `-7` on embedded (a float, truncated on write), `-6` on `gtfn` and DaCe                                                                                                                                          | D5                   |
| F8  | `IfStmt`                                                                          | **DaCe executes both branches**, whatever the condition: it has no `visit_IfStmt`. `gtfn` with transforms: `AssertionError`                                                                                      | none: a defect       |
| F9  | `{out} ← {e1, e2}`                                                                | first element on `gtfn`; `AssertionError` elsewhere. A comment in `inference.py` says it is allowed                                                                                                              | D6                   |
| F10 | scalar argument to `as_fieldop`; field read on a domain with an extra dimension   | accepted, except DaCe: `AssertionError`                                                                                                                                                                          | D7                   |
| F11 | `scan` whose init is a program parameter                                          | works only without transforms; `Undefined symbol` with a pipeline                                                                                                                                                | D8                   |
| F12 | empty domain `[2, 2[`; reversed domain `[3, 1[`                                   | empty: `StopIteration` on embedded, no-op elsewhere. Reversed: also an error on DaCe                                                                                                                             | D9                   |
| F13 | `mod` with negative operands                                                      | sign of the divisor on embedded, of the dividend on DaCe and, for integers, on `gtfn`. `gtfn` does not compile it for floats                                                                                     | DSL rule `expr-mod`  |
| F14 | `maximum`, `minimum` with one NaN                                                 | NaN on embedded; `gtfn` drops a NaN second operand, DaCe a NaN first operand                                                                                                                                     | DSL ADR `XXXC` §5    |
| F15 | `floordiv`                                                                        | floor, except `gtfn`: does not compile (#1136)                                                                                                                                                                   | DSL rule `num-floor` |

F8 is silent wrong code, but no path from the frontend to DaCe reaches it today: only the `gtfn` pipeline and hand-written programs produce `IfStmt`. The one test of `IfStmt` does not run on DaCe.

Not a disagreement, but a limit of what a program can promise: reading outside a field gives an error on embedded and arbitrary memory on the compiled backends.

## 4. The definition

### 4.1 Location and form

`docs/development/next/gtir/`: `index`, `syntax`, `types`, `semantics`, `builtins`, `profiles`, and a `tables.toml` that holds the rule index and the builtin tables. Rule ids start with `gtir-`, which gives anchors `rule-gtir-…` that do not clash with the DSL reference. Each rule has a statement, the formal rule, and at least one case.

### 4.2 Syntax

**Abstract syntax** is normative: the grammar of `ir.py` nodes, plus the constraints that the node classes do not state. Examples are that `tuple_get` takes a literal index, that the second argument of `cast_` is a type builtin, and that `shift` takes offset and index in pairs.

**Concrete syntax** is the one of `pretty_parser.py`, without the two removed productions. Because it cannot carry parameter types, a case states them in a separate signature (§5.2). This needs no change in `src/`. Typed parameters in the text are a later proposal, with its own PR.

### 4.3 Typing

Judgement: `Γ; O ⊢ e : τ`, with `Γ` the types of symbols and `O` the offset provider type. Types are scalars, tuples, lists `List[τ, L]`, fields `Field[D̄, τ]`, domains, iterators `It[P̄, D̄, τ]` (position and defined dimensions) and functions. Two examples:

```text
Γ; O ⊢ x : It[P̄, D̄, τ]    D̄ ⊆ P̄                 Γ; O ⊢ x : It[P̄, D̄, τ]    O(o) = (A × L → B)    A ∈ P̄
─────────────────────────── gtir-type-deref      ─────────────────────────────────────────────────── gtir-type-shift
Γ; O ⊢ deref(x) : τ                              Γ; O ⊢ shift(o, i)(x) : It[P̄[A ↦ B], D̄, τ]
```

Lambdas are monomorphic, as the current inference documents. `DeferredType` and the `"unknown"` position are devices of the inference algorithm and are not types of the language.

### 4.4 Semantics

**Values.** Scalars of a dtype, tuples, lists, and one *undefined* value `⊥`. A **position** `p` maps dimensions to integers, or is the invalid position `✗`.

- A **field** is a partial map from positions to values. Its domain is part of the value.
- A **list** over local dimension `L` is a partial map from neighbour indices to values (D3).
- An **iterator** is a pair `(g, p)` of an accessor `g` and a position.

**Iterators.** `T` is the connectivity table of offset `o`, from dimension `A` to `B`. Shifts in one call apply from left to right, and shifting `✗` gives `✗`.

```text
⟦deref⟧(g, p)       = g(p), and ⊥ if p = ✗ or g is not defined at p
⟦can_deref⟧(g, p)   = (p ≠ ✗)
⟦shift(o, i)⟧(g, p) = (g, p')   with p' = p[A removed, B ↦ T(p(A), i)],  ✗ if that entry is a skip value
⟦shift(A→B, n)⟧(g, p) = (g, p') with p' = p[A removed, B ↦ p(A) + n];  ADR 0026 for staggered dimensions
⟦lift(s)⟧(it₁ … itₙ)            the iterator whose deref after shifts σ is s(σ(it₁) … σ(itₙ))
```

`can_deref` tests for a valid position, not for a position inside the field. That is what the typing rule's comment and the embedded implementation say.

**Field operators.** `as_fieldop(s, D)(f₁ … fₙ)` is the field on `D` with value `s((f₁, p) … (fₙ, p))` at `p`. For `scan(s, fwd, init, K)` the values along `K` are the states of a fold over the `K` range *of `D`*, so `D` decides where the scan starts. When `D` is written explicitly and starts elsewhere than the demand (below), the program is undefined (D1).

**Domain-less field operators** have no value of their own. They are defined by *elaboration*: a program is first completed with the domains that its targets demand, and the completed program has the semantics above. For everything but `scan`, the choice of a large enough domain does not matter. For `scan` it does, so the elaboration must be specified exactly:

- the demand on a `let`-bound field is the hull of the demands of all its uses;
- as a consequence, replacing a `let`-bound domain-less scan by its definition is not always valid.

**Strictness.** An operation on `⊥` gives `⊥`, except in the branch of `if_` that is not selected (D4). A program whose `SetAt` would write `⊥` is *undefined*: nothing is required of its result.

**Statements.** `SetAt(e, D, t)` writes the value of `e` to `t` on `D` and leaves `t` unchanged elsewhere. If the value at one point depends on another point that the statement writes, the program is undefined (D2). Statements run in order. `IfStmt` runs one branch.

**Scalars** follow the DSL reference, except where §6 says otherwise. Integer overflow and integer division by zero give `⊥`, so an unselected branch of `if_` may contain them. All configurations agree on that for the division.

### 4.5 Profiles

A profile is a set of constructs and forms that an implementation claims to accept. First cut, from §2.2 and the probes:

| Profile    | Contents                                                                                                                                      | Expected to claim it                                   |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `field`    | what the frontend emits                                                                                                                       | `roundtrip`, `gtir`, `gtfn`, DaCe                      |
| `iterator` | `field`, plus `lift`, `can_deref`, `index`, reductions with a lambda, explicit domains                                                        | `roundtrip`, `gtir`, `gtfn`                            |
| `lowered`  | explicit domains, `Temporary`, `IfStmt`, `can_deref`, `index`; no `concat_where`, `broadcast`, `neighbors`, `reduce`, list builtins or `lift` | `gtfn` without transforms, embedded without transforms |

Phase 1 fixes the exact borders by reading what each consumer checks on entry. A construct outside a claimed profile is a skip; a failure inside it is a deviation.

### 4.6 Verdicts

`accept`, `reject` and `undefined`, as in the DSL reference. **What `reject` binds is D10**, because GTIR has no diagnostic type comparable to `DSLError`.

## 5. Interpreter and suite

### 5.1 Reference interpreter

- In the test tree: one function per rule, named after the rule id. Fields are dictionaries from positions to values, so nothing depends on array semantics.
- It may import the node classes, the parser and the type classes. It must not import `iterator/embedded.py`, the passes or the type inference; a test enforces that.
- It has its own checker for §4.3 and its own elaboration for §4.4.
- It reports `undefined` explicitly, including reads outside a field and overlapping assignments.

### 5.2 Cases

One directory per rule group, two files per case:

```text
# rule: gtir-sem-scan-start
# expect: accept
# requires: field
p(a, out) {
  out @ c⟨ KDimᵥ: [0, 3[ ⟩ ← as_fieldop(λ(s) → ·⟪KDimᵥ→KDimᵥ, 1⟫(s), c⟨ KDimᵥ: [0, 3[ ⟩)(
      as_fieldop(scan(λ(c, x) → c + ·x, True, 0.0, KDimᵥ))(a));
}
```

A TOML file beside it gives the parameter types, connectivities, inputs with their origins, and expected outputs. The loader strips the header, since the parser accepts no comments. Expected values are computed by hand and checked against the reference interpreter; if the two differ, the case is not merged until the reason is understood.

### 5.3 Adapters and deviations

An adapter is one function, `run(program, signature, arguments, offset_provider) → outputs`, and the profiles it claims. An implementation outside this repository needs only the case files and such a function.

Deviations are recorded per case *and implementation*, each with its tracking issue and its **symptom** (a wrong value, or an exception type). A deviation is a strict expected failure that must fail with that symptom. The DSL suite's agent recommends both from experience: some of its expected failures can fail for the wrong reason.

### 5.4 Beyond hand-written cases

- **Harvest.** Existing GTIR tests become cases where they show a rule. The recorded frontend programs (§2.2) are a second source.
- **Random programs.** `hypothesis`, already a test dependency, generates well-typed programs whose reference result is defined. Adapters must agree with the interpreter.
- **Passes.** Each pass is applied to each case, and the interpreter runs the program before and after. A pass that moves the start of a scan (F1) is the kind of change this finds.

### 5.5 Shared infrastructure

The DSL suite's agent agrees with splitting its `_tables.py` into a shared core and with these terms:

- **Shared:** table loading, case headers, tracking references, the rule index and generated page blocks, generic consistency checks, strict expected failures.
- **Separate:** rule tables, cases, runners.
- The core uses only the standard library and is loaded by path, because `next_tests/__init__.py` imports `gt4py`.
- Its existing branch stays untouched; it splits its work into new branches.

The core is introduced in a small PR of its own, before either suite, so that neither waits for the review of the other (D12). Tracking references name an issue or a draft, `draft:<name>`, without requiring the draft's file, because the drafts are not part of the PRs.

## 6. Decisions, accepted as recommended

| #       | Question                                                                             | Recommendation                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ------- | ------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **D1**  | What does an explicit domain of a `scan` mean when its consumer demands another one? | **Undefined if the two start at different levels.** No program that stays defined then depends on whether an implementation replaces the domain, and nothing in `src/` changes. The replacement is deliberate: `infer_expr` has `keep_existing_domains`, off by default. Alternative: the explicit domain is **binding**. That makes the meaning local to the expression, but only embedded without transforms does it today; the pipelines and `gtfn` would have a defect. It can be adopted later without changing any defined program. Either way, reading outside an explicit domain is undefined (F2). |
| **D2**  | Assignment where the right-hand side reads its target                                | Defined when each point reads only itself, which covers F4. **Undefined when a point reads another point that the statement writes** (F3). Of the 527 recorded frontend programs, 5 name their target in the expression, and all 5 read only the same point, two of them inside a scan. Defining it as "evaluate, then write" would oblige `gtfn` to detect overlap and copy, where today it races. DaCe's lowering has code for the case (`target_is_also_used_as_input`), so its result is worth reporting either way.                                                                                    |
| **D3**  | Neighbour lists with skip values                                                     | **Positional.** Index `i` is neighbour `i`, and reading a skipped one is undefined; `reduce` and `map_list` skip them. It matches `shift` and the compiled backends. Embedded compacts the list and deviates.                                                                                                                                                                                                                                                                                                                                                                                               |
| **D4**  | Strictness                                                                           | `if_` evaluates only the selected branch. **`and_` and `or_` are strict**, so F6 is undefined and DaCe conforms. The DSL's short-circuiting `and`/`or` must then lower to `if_`.                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **D5**  | `divides` on integers                                                                | **Result of the operand type, truncated toward zero**, as the compiled backends and the type rule have it. The DSL decided that `/` on integers gives `float64`; the frontend would insert casts. This *departs* from "scalars follow the DSL", which I proposed before.                                                                                                                                                                                                                                                                                                                                    |
| **D6**  | Tuple target shorter than the expression                                             | **Reject.** Only `gtfn` accepts it. Phase 1 first checks the recorded programs for uses.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| **D7**  | Scalar arguments and implicit broadcast in `as_fieldop`                              | **Accept both.** A scalar is a field without dimensions.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| **D8**  | Free symbols inside a stencil, `scan` init included                                  | **Accept**, with lexical scope. PR #3066 goes in this direction for the scan init.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| **D9**  | Empty and reversed ranges                                                            | **Both are empty domains**, and writing on them does nothing.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| **D10** | What does `reject` oblige an implementation to do?                                   | **Nothing for backends:** they are bound only on accepted programs. The type inference gets its own adapter and must raise, with any exception for now.                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| **D11** | Names of builtins                                                                    | A parameter of a `lambda` or `let` may shadow a builtin; a function definition, a program parameter and a temporary may not take its name (settled on 2026-12-23, as the node classes have it). Shadowing by a `let` works on all configurations today.                                                                                                                                                                                                                                                                                                                                                     |
| **D12** | Shared core as a separate small PR first?                                            | **Yes** (§5.5).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |

The rule behind D1 also affects users, whatever the answer: where a field operator's scan starts depends on which levels its consumer reads. The DSL reference has to state that when it reaches scans, so I would pass the decision on to its agent.

## 7. Phases

Each phase ends with a report and a commit on this branch. Every phase runs its value cases on all adapters.

| Phase | Work                                                                                                        | Done when                                                                                                          |
| ----- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **0** | This plan; decisions of §6                                                                                  | D1 to D5 are settled                                                                                               |
| **1** | Shared core (after D12); rule index; `syntax` and `types` pages; loader, adapters, checker; profile borders | every node and builtin has a syntax and a typing rule, each with an accepting and a rejecting case                 |
| **2** | Semantics of iterators, field operators, scalars and statements; interpreter for them                       | every rule of these groups has a value case that passes or is a recorded deviation                                 |
| **3** | Scans, elaboration, lists, `lift`, `concat_where`, the `lowered` profile                                    | the interpreter runs the recorded frontend programs (the recording has to be extended with types and inputs first) |
| **4** | Harvest, random programs, checks of the passes                                                              | each pass has been run on every case                                                                               |
| **5** | ADR, issue drafts for the defects, division into PRs                                                        | the author approves what is opened                                                                                 |

### 7.1 After phase 4

The six changes that phase 4 made to the definition were accepted on 2026-12-24. They are decisions 18 to 23 of the ADR.

Existing tests that stay outside the definition: `test_sparse_input_field_v2v` (lists of two connectivities in one `reduce`) and `test_cast` (2147483648 as `int32`).

Names that avoid the DSL suite's: issue drafts in `gtir-issue-drafts/`, ADR placeholder `XXXG`.

First issue drafts, from §3: F3 on DaCe, DaCe's `list_get` (F5), F8, F11, F12, and the leftover grammar productions. F1 joins them only if D1 makes explicit domains binding. None is filed without approval.

### 7.2 Division into upstream PRs (proposal)

Nothing is opened in `GridTools/gt4py` before the author asks for it. The stack in the fork has 8 PRs, 12600 lines, of which 516 files are cases. The proposal keeps this division, because the CI ran on each PR as it is:

|     | PR in the fork | Content                                                 | Depends on                         |
| --- | -------------- | ------------------------------------------------------- | ---------------------------------- |
| 1   | #30            | ADR                                                     | nothing; it can be based on `main` |
| 2   | #29            | infrastructure shared with the DSL suite                | nothing                            |
| 3   | #31            | syntax                                                  | 1, 2                               |
| 4   | #33            | types                                                   | 3                                  |
| 5   | #34            | semantics of stencils, scalars and statements; backends | 4                                  |
| 6   | #35            | lists, `concat_where`, scans                            | 5, and the decision on #3129       |
| 7   | #36            | checks of the passes                                    | 6                                  |
| 8   | #37            | random programs                                         | 7                                  |

1. **The ADR goes first and alone**, so that the maintainers can discuss the decisions before they review 12000 lines. #29 can go at the same time.
2. **The scans depend on #3129**, which gives each scan an explicit vertical range. To be decided by the author: wait for it, or open PR 6 with the present rules and change them later.
   - I expect that decisions 1 and 21 become one rule, the range is binding, and that decisions 17 and 18, on the first level of a scan without a domain, are not needed any more. This is not checked.
   - With #3129 merged, no case of the suite breaks: one expected failure passes, and one test asks for an example of a new pass. But the cases have scans in the present form. The programs that the frontend generates with #3129 have not been run on the interpreter.
   - #3120 and #3114 change how every scan is written in GTIR. If one of them is merged, all cases with a scan have to change.
3. **The number of the ADR** replaces `XXXG` when it is opened. On `main` the last one is 0030, and several open PRs use 0031.
4. **The DSL suite** uses #29 too. Whichever stack is opened first takes it along, and the other one is rebased on `main` after it is merged.
5. **References** to `draft:<name>` in `deviations.toml` become issue numbers as the issues are filed. The suite allows both.

**Cost in CI.** The suite takes 4 minutes with 4 workers, or 15 CPU minutes: 9 for the backends, 3 for the passes, 2 for the random programs. The jobs `test_next` for `internal` and `dace` took 14 to 20 minutes with the suite. Their times vary too much between runs to measure the difference.

## 8. Risks

- **The definition moves with open PRs.** Dimension classes (#2899, #2907) and the runtime scan init (#3066) change types or builtins. The definition follows `main` and is updated when they merge.
- **Elaboration may be hard to state briefly.** Domain inference has options, such as the maximum domain on unstructured shifts. If results depend on them for `scan`, that is a further decision.
- **Cost in CI.** Each case compiles on `gtfn` and DaCe. Cases that test the same profile can be statements of one program; the budget is set in phase 2, with measured times.
- **Decisions pile up.** The DSL suite collected 25 before the maintainers saw any. An early PR of the GTIR stack states D1 to D5, so that they can be shown to them before phase 2.

## Appendix A: method and limits

- **Probes.** `nice uv run python gtir-probes/run_all.py` parses each textual program, sets the parameter types from the arguments, compiles it with `Backend.compile` and runs it in a child process, so that a crash is recorded. At most four processes run at a time.
- **Recording.** `gtir-probes/gtir_dump.py` is a pytest plugin that wraps the roundtrip executor. It needs `GT4PY_BUILD_JOBS_MODE=serial`; otherwise compilation happens in worker processes that do not load it. It ran on the `ffront` integration tests with `roundtrip.default`: 462 passed, 5 skipped, 26 expected failures. For one program the `gtfn` passes raised a `KeyError`, so 526 have an "after" count. The counts are in `gtir-probes/frontend_constructs.txt`; the recorded programs are not committed.
- **Random programs.** On the branch `gtir-definition-random-programs`, `gtir-probes/random_search.py` searches for failures on new programs, and `gtir-probes/random_reduce.py` shortens one. `OUT` is the directory for the programs that fail. The counts are in `gtir-probes/random_results.txt`.
- **Not run:** GPU backends, `double_roundtrip`, roundtrip with temporaries as a separate configuration, and 64-bit variants of the scalar probes. The programs in `docs/` and `examples/` were run in phase 4, see `gtir-probes/replay_results.txt`.
- **Read only in part:** the DaCe lowering, the `gtfn` lowering and most passes. Statements about them rest on the probes and on the lines cited.
- **Taken from the DSL suite's agent, not re-run here:** a function definition named like a builtin fails with "Multiple definitions of symbol" (D11); `3 ** 39` on `int64` has wrong last digits on `gtfn` and DaCe.
