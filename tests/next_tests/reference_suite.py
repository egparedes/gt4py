# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Common parts of the conformance suites of GT4Py Next.

A suite consists of the pages of a language reference, a `tables.toml` file with
the index of its rules, and a directory of cases, each of which shows one rule.
This module reads the tables and the headers of the cases, renders the generated
blocks of the pages, checks that the parts agree, and handles known deviations.
How a case is run belongs to each suite.

A suite is described by a module-level `SUITE` in `tests/next_tests/<package>/_suite.py`.
`scripts/python/reference_suite.py` finds these modules and imports them in an
environment without `gt4py`, so they and this module can only use the standard library.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import pathlib
import re
import tomllib
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence, Set
from typing import Any, Final, Literal


REPO_ROOT: Final = pathlib.Path(__file__).resolve().parents[2]

#: What a case expects of an implementation. `undefined` means that the case is
#: valid but nothing is required of its result.
EXPECTS: Final = ("accept", "reject", "undefined")
STATUSES: Final = ("implemented", "proposed")

_RULE_KEYS: Final = frozenset({"id", "chapter", "title"})
_OPTIONAL_RULE_KEYS: Final = frozenset({"no_accept", "no_reject", "pending"})
_DEVIATION_KEYS: Final = frozenset({"cases", "implementations", "tracking", "symptoms"})
_HEADER_RE: Final = re.compile(r"^# ([a-z]+): (.+)$")
_TRACKING_RE: Final = re.compile(r"^(#\d+|draft:[a-z0-9]+(-[a-z0-9]+)*)$")
_SYMPTOM_RE: Final = re.compile(r"^[A-Za-z_]\w*(: .+)?$")
#: What `pytest.raises` raises if there is no exception.
_ACCEPTED: Final = "Failed: ^DID NOT RAISE"
_BLOCK_RE: Final = re.compile(
    r"(<!-- generated: (?P<name>[a-z0-9-]+) -->\n)(?P<body>.*?)(<!-- end generated: (?P=name) -->)",
    re.DOTALL,
)

Tables = Mapping[str, Any]


# -- Description of a suite -----------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Suite:
    """Where the parts of a conformance suite are, and which conventions it uses.

    Attributes:
        name: Name of the suite, used in messages.
        cases_dir: Directory of the cases, with one subdirectory per chapter.
        pages_dir: Directory of the pages and of `tables.toml`.
        chapters: The pages that state rules, by file name without extension.
        other_pages: The remaining pages with generated blocks.
        case_glob: Pattern of the case files in `cases_dir`. Names that start with
            an underscore are never cases.
        header_keys: Header keys of a case in addition to the common ones.
        rule_keys: Keys of a rule in `tables.toml` in addition to the common ones.
        implementations: The implementations that can have known deviations.
        has_status: Whether rules and cases have a status, `implemented` or `proposed`.
        cross_chapters: Chapters whose rules have cases in the directories of other chapters.
        value_chapters: Chapters on what valid programs compute. Their rules have no
            rejecting cases, and need no `no_reject` for that.
        links: `sphinx` for pages built with Sphinx, `github` for pages read on GitHub.
        extra_blocks: Renders the generated blocks that only this suite has, by block name.
    """

    name: str
    cases_dir: pathlib.Path
    pages_dir: pathlib.Path
    chapters: tuple[str, ...]
    other_pages: tuple[str, ...] = ("index",)
    case_glob: str = "*/*.py"
    header_keys: tuple[str, ...] = ()
    rule_keys: tuple[str, ...] = ()
    implementations: tuple[str, ...] = ()
    has_status: bool = False
    cross_chapters: tuple[str, ...] = ()
    value_chapters: tuple[str, ...] = ()
    links: Literal["sphinx", "github"] = "sphinx"
    extra_blocks: Callable[[Suite], Mapping[str, str]] = lambda suite: {}

    @property
    def pages(self) -> tuple[str, ...]:
        return (*self.other_pages, *self.chapters)

    @functools.cached_property
    def tables(self) -> Tables:
        with (self.pages_dir / "tables.toml").open("rb") as f:
            return tomllib.load(f)

    @functools.cached_property
    def rules(self) -> dict[str, dict[str, Any]]:
        """The entries of the rule index, by id."""
        rules: dict[str, dict[str, Any]] = {}
        optional = {*_OPTIONAL_RULE_KEYS, *self.rule_keys}
        if self.has_status:
            optional |= {"status", "tracking"}
        for rule in self.tables.get("rule", []):
            _check_keys(f"Rule '{rule.get('id')}'", rule, _RULE_KEYS, optional)
            if rule["id"] in rules:
                raise ValueError(f"Rule '{rule['id']}' is defined twice.")
            if rule["chapter"] not in self.chapters:
                raise ValueError(f"Rule '{rule['id']}': unknown chapter '{rule['chapter']}'.")
            if self.has_status:
                _check_status(f"Rule '{rule['id']}'", rule)
            rules[rule["id"]] = rule
        return rules

    @functools.cached_property
    def cases(self) -> dict[str, Case]:
        """The cases, by id."""
        paths = sorted(self.cases_dir.glob(self.case_glob))
        cases = [load_case(self, path) for path in paths if not path.name.startswith("_")]
        for path in sorted(self.cases_dir.rglob(f"*{pathlib.PurePath(self.case_glob).suffix}")):
            if path not in paths and not path.name.startswith("_"):
                name = path.relative_to(self.cases_dir).as_posix()
                raise ValueError(f"File '{name}' is not matched by '{self.case_glob}'.")
        by_id = {case.id: case for case in cases}
        if len(by_id) != len(cases):
            raise ValueError(f"Suite '{self.name}' has two cases with the same id.")
        return by_id

    @functools.cached_property
    def deviations(self) -> dict[tuple[str, str], Deviation]:
        """The deviations listed in `deviations.toml`, by case id and implementation."""
        return load_deviations(self.cases_dir / "deviations.toml")

    def deviation(self, case: Case, implementation: str) -> Deviation | None:
        """How `implementation` is known to fail on `case`: as listed, or as a proposed case."""
        return case.deviation or self.deviations.get((case.id, implementation))


# -- Tracking references --------------------------------------------------------


def check_tracking(tracking: str) -> None:
    """Raise `ValueError` unless `tracking` is `#<number>` or `draft:<name>`.

    The first form is an issue, the second one an issue that is not filed yet.
    """
    if not _TRACKING_RE.match(tracking):
        raise ValueError(f"'{tracking}' is neither '#<number>' nor 'draft:<name>'.")


def format_tracking(tracking: str) -> str:
    """Markdown for a tracking reference: a link for an issue, a name for a draft."""
    check_tracking(tracking)
    if tracking.startswith("#"):
        return f"[{tracking}](https://github.com/GridTools/gt4py/issues/{tracking[1:]})"
    return f"issue draft `{tracking.removeprefix('draft:')}`"


def _check_keys(
    what: str, entry: Mapping[str, Any], required: Set[str], optional: Set[str] = frozenset()
) -> None:
    if missing := required - entry.keys():
        raise ValueError(f"{what}: missing keys: {', '.join(sorted(missing))}.")
    if unknown := entry.keys() - required - optional:
        raise ValueError(f"{what}: unknown keys: {', '.join(sorted(unknown))}.")


def _check_status(what: str, entry: Mapping[str, Any]) -> None:
    status = entry.get("status")
    if status not in STATUSES:
        raise ValueError(f"{what}: 'status' must be one of {STATUSES}, got '{status}'.")
    if (status == "proposed") != ("tracking" in entry):
        raise ValueError(f"{what}: 'tracking' goes with the status 'proposed', and only with it.")
    if "tracking" in entry:
        check_tracking(entry["tracking"])


# -- Cases ----------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Case:
    """A case of a conformance suite, described by the header of its file.

    Attributes:
        id: `<chapter directory>/<file name without extension>`.
        path: The file of the case.
        rule: Id of the rule that the case shows.
        expect: What an implementation has to do with it.
        status: Status of the case, in suites that have one.
        deviation: How every implementation fails on the case, if it is a proposed one.
        extra: The header keys that only this suite has.
        source: Text of the file after the header.
    """

    id: str
    path: pathlib.Path
    rule: str
    expect: Literal["accept", "reject", "undefined"]
    status: Literal["implemented", "proposed"] | None
    deviation: Deviation | None
    extra: Mapping[str, str]
    source: str = dataclasses.field(repr=False)

    @property
    def chapter(self) -> str:
        return self.id.split("/")[0]


def split_header(text: str) -> tuple[dict[str, str], str]:
    """Split the text of a case into its header and the rest.

    The header consists of `# key: value` lines. A license header, that is, a
    block of comment lines and the blank lines after it, can come first. A comment
    directly after the header is an error, because it can be a misspelt key.

    Examples:
        >>> split_header("# rule: a-rule\\n# expect: accept\\n\\nx + 1\\n")
        ({'rule': 'a-rule', 'expect': 'accept'}, '\\nx + 1\\n')
    """
    lines = text.splitlines(keepends=True)
    i = 0
    if lines and not _HEADER_RE.match(lines[0].rstrip()):
        while i < len(lines) and lines[i].startswith("#"):
            i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
    header: dict[str, str] = {}
    while i < len(lines) and (m := _HEADER_RE.match(lines[i].rstrip())):
        key, value = m.groups()
        if key in header:
            raise ValueError(f"Header key '{key}' is given twice.")
        header[key] = value.strip()
        i += 1
    if header and i < len(lines) and lines[i].startswith("#"):
        raise ValueError(f"Not a header line: '{lines[i].strip()}'.")
    return header, "".join(lines[i:])


def load_case(suite: Suite, path: pathlib.Path) -> Case:
    case_id = f"{path.parent.name}/{path.stem}"
    try:
        header, source = split_header(path.read_text(encoding="utf-8"))
        required = {"rule", "expect"}
        status_keys = {"status", "tracking", "symptoms"} if suite.has_status else set()
        _check_keys("header", header, required, status_keys | set(suite.header_keys))
        if header["expect"] not in EXPECTS:
            raise ValueError(f"'expect' must be one of {EXPECTS}, got '{header['expect']}'.")
        if suite.has_status:
            _check_status("header", header)
        if (header.get("status") == "proposed") != ("symptoms" in header):
            raise ValueError("'symptoms' goes with the status 'proposed', and only with it.")
        deviation = None
        if "symptoms" in header:
            symptoms = tuple(symptom.strip() for symptom in header["symptoms"].split(";"))
            deviation = Deviation(header["tracking"], symptoms)
    except ValueError as e:
        raise ValueError(f"Case '{case_id}': {e}") from e
    return Case(
        id=case_id,
        path=path,
        rule=header["rule"],
        expect=header["expect"],  # type: ignore[arg-type]  # checked above
        status=header.get("status"),  # type: ignore[arg-type]  # checked above
        deviation=deviation,
        extra={k: v for k, v in header.items() if k in suite.header_keys},
        source=source,
    )


# -- Known deviations -----------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Deviation:
    """How an implementation is known to fail on a case.

    A symptom is `accepted`, for an invalid case that is accepted, or the type name of
    the exception that running the case raises, which `: <regular expression>` can follow
    to search for in its message. A case that is run in several ways can have several.

    Attributes:
        tracking: Tracking reference of the defect.
        symptoms: The failures that the defect explains.
    """

    tracking: str
    symptoms: tuple[str, ...]

    def __post_init__(self) -> None:
        check_tracking(self.tracking)
        if not self.symptoms:
            raise ValueError("A deviation needs at least one symptom.")
        for symptom in self.symptoms:
            if not _SYMPTOM_RE.match(symptom):
                raise ValueError(f"Invalid symptom '{symptom}'.")
            try:
                re.compile(symptom.partition(": ")[2])
            except re.error as e:
                raise ValueError(f"Invalid pattern in the symptom '{symptom}': {e}.") from e

    def explains(self, error: BaseException) -> bool:
        for symptom in self.symptoms:
            if symptom == "accepted":
                symptom = _ACCEPTED
            name, _, pattern = symptom.partition(": ")
            if type(error).__name__ == name and re.search(pattern, str(error)):
                return True
        return False


class KnownDeviation(Exception):
    """An implementation failed on a case in the way that its deviation records."""


def load_deviations(path: pathlib.Path) -> dict[tuple[str, str], Deviation]:
    """Read the deviations of a suite, by case id and implementation.

    The file has `[[deviation]]` tables with the keys `cases`, `implementations`,
    `tracking` and `symptoms`.
    A suite without deviations does not need the file.
    """
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        tables = tomllib.load(f)
    _check_keys(f"'{path.name}'", tables, frozenset(), {"deviation"})
    deviations: dict[tuple[str, str], Deviation] = {}
    for entry in tables.get("deviation", []):
        _check_keys("Deviation", entry, _DEVIATION_KEYS)
        deviation = Deviation(entry["tracking"], tuple(entry["symptoms"]))
        for case in entry["cases"]:
            for implementation in entry["implementations"]:
                if (case, implementation) in deviations:
                    raise ValueError(
                        f"Case '{case}' has two deviations of implementation '{implementation}'."
                    )
                deviations[case, implementation] = deviation
    return deviations


@contextlib.contextmanager
def known_deviation(deviation: Deviation | None) -> Iterator[None]:
    """Raise `KnownDeviation` instead of the failure that `deviation` records.

    Together with `pytest.mark.xfail(strict=True, raises=KnownDeviation)`, a test
    then fails if the case passes and also if it fails in another way.
    """
    try:
        yield
    # Not only `Exception`: the outcomes of pytest, such as the one of `pytest.fail`,
    # derive from `BaseException`.
    except BaseException as e:
        if deviation is not None and deviation.explains(e):
            raise KnownDeviation(f"{deviation.tracking}: {type(e).__name__}: {e}") from e
        raise


# -- Generated blocks of the pages ------------------------------------------------


def render_table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """A Markdown table in the canonical form of `mdformat-tables`."""
    cells = [[c.replace("|", "\\|") for c in row] for row in (header, *rows)]
    widths = [max(3, *(len(row[i]) for row in cells)) for i in range(len(header))]

    def line(row: Sequence[str]) -> str:
        return "| " + " | ".join(c.ljust(w) for c, w in zip(row, widths, strict=True)) + " |"

    return (
        "\n".join([line(cells[0]), line(["-" * w for w in widths]), *map(line, cells[1:])]) + "\n"
    )


def rule_anchor(suite: Suite, rule_id: str) -> str:
    """The line of a page that makes a rule a link target."""
    return f"(rule-{rule_id})=" if suite.links == "sphinx" else f'<a id="rule-{rule_id}"></a>'


def rule_link(suite: Suite, rule_id: str) -> str:
    """Markdown for a link to a rule, from any page of the suite."""
    if suite.links == "sphinx":
        return f"{{ref}}`{rule_id} <rule-{rule_id}>`"
    return f"[{rule_id}]({suite.rules[rule_id]['chapter']}.md#rule-{rule_id})"


def render_rules(suite: Suite, chapter: str | None = None) -> str:
    """The rule index of a chapter, or of the whole suite."""
    rows = []
    for rule in suite.rules.values():
        if chapter not in (None, rule["chapter"]):
            continue
        row = [rule_link(suite, rule["id"]), rule["title"] if chapter else rule["chapter"]]
        if suite.has_status:
            tracking = f" ({format_tracking(rule['tracking'])})" if "tracking" in rule else ""
            row.append(rule["status"] + tracking)
        if "pending" in rule:
            row[-1] += "; pending decision"
        rows.append(row)
    header = ["Rule", "Statement" if chapter else "Chapter"]
    return render_table([*header, "Status"] if suite.has_status else header, rows)


def render_blocks(suite: Suite) -> dict[str, str]:
    """The content of every generated block, by block name.

    All suites have `rules-all` and one `rules-<chapter>` per chapter.
    """
    blocks = {f"rules-{chapter}": render_rules(suite, chapter) for chapter in suite.chapters}
    return {"rules-all": render_rules(suite), **blocks, **suite.extra_blocks(suite)}


def update_page(text: str, blocks: Mapping[str, str]) -> str:
    """Replace the generated blocks in the text of a page.

    Examples:
        >>> page = "<!-- generated: a -->\\nold\\n<!-- end generated: a -->"
        >>> print(update_page(page, {"a": "new\\n"}))
        <!-- generated: a -->
        <BLANKLINE>
        new
        <BLANKLINE>
        <!-- end generated: a -->
    """

    def replace(m: re.Match[str]) -> str:
        name = m.group("name")
        if name not in blocks:
            raise ValueError(f"Unknown generated block '{name}'.")
        return f"{m.group(1)}\n{blocks[name]}\n{m.group(4)}"

    return _BLOCK_RE.sub(replace, text)


def outdated_pages(suite: Suite, *, write: bool = False) -> list[pathlib.Path]:
    """The pages whose generated blocks differ from the tables; rewritten if `write`."""
    blocks = render_blocks(suite)
    outdated = []
    for page in suite.pages:
        path = suite.pages_dir / f"{page}.md"
        text = path.read_text(encoding="utf-8")
        new = update_page(text, blocks)
        if new != text:
            outdated.append(path)
            if write:
                path.write_text(new, encoding="utf-8")
    return outdated


# -- Consistency ----------------------------------------------------------------


def check_cases(suite: Suite) -> list[str]:
    """Problems of the cases and deviations: unknown rules, wrong directories, stale entries."""
    problems = []
    known = [(case, case.deviation) for case in suite.cases.values() if case.deviation]
    for case in suite.cases.values():
        if case.rule not in suite.rules:
            problems.append(f"Case '{case.id}' names an unknown rule '{case.rule}'.")
        elif (chapter := suite.rules[case.rule]["chapter"]) != case.chapter and (
            chapter not in suite.cross_chapters
        ):
            problems.append(f"Case '{case.id}' shows a rule of the chapter '{chapter}'.")
    for (case_id, implementation), deviation in suite.deviations.items():
        if implementation not in suite.implementations:
            problems.append(f"Deviation of an unknown implementation '{implementation}'.")
        if case_id not in suite.cases:
            problems.append(f"Deviation of '{implementation}' on an unknown case '{case_id}'.")
        elif suite.cases[case_id].status == "proposed":
            problems.append(f"Deviation of '{implementation}' on a proposed case '{case_id}'.")
        else:
            known.append((suite.cases[case_id], deviation))
    problems += [
        f"Case '{case.id}' has the symptom 'accepted', but expects '{case.expect}'."
        for case, deviation in known
        if "accepted" in deviation.symptoms and case.expect != "reject"
    ]
    return problems


def check_coverage(suite: Suite) -> list[str]:
    """Rules without an accepting or a rejecting case and without a reason for that.

    The reason is given in the rule index, as `no_accept` or `no_reject`. Cases with
    an undefined result count as accepting.
    """
    problems = []
    for rule_id, rule in suite.rules.items():
        rejecting = [
            case.expect == "reject" for case in suite.cases.values() if case.rule == rule_id
        ]
        for key, kind, covered in (
            ("no_accept", "accepting", not all(rejecting)),
            ("no_reject", "rejecting", any(rejecting)),
        ):
            if key == "no_reject" and rule["chapter"] in suite.value_chapters:
                if covered or key in rule:
                    problems.append(
                        f"Rule '{rule_id}' is on values, but has rejecting cases or '{key}'."
                    )
            elif covered and key in rule:
                problems.append(f"Rule '{rule_id}' has {kind} cases, but also '{key}'.")
            elif not covered and key not in rule:
                problems.append(f"Rule '{rule_id}' has no {kind} case and no '{key}'.")
    return problems


def check_status(suite: Suite, *, other_evidence: Collection[str] = ()) -> list[str]:
    """Rules whose status does not agree with the one of their cases.

    Args:
        suite: A suite with `has_status`.
        other_evidence: Ids of the proposed rules that something other than a case
            shows not to be implemented.
    """
    problems = []
    for rule_id, rule in suite.rules.items():
        cases = [case for case in suite.cases.values() if case.rule == rule_id]
        proposed = [case.id for case in cases if case.status == "proposed"]
        if rule["status"] == "implemented" and proposed:
            problems.append(f"Rule '{rule_id}' is implemented, with proposed cases: {proposed}.")
        if (
            rule["status"] == "proposed"
            and cases
            and not proposed
            and rule_id not in other_evidence
        ):
            problems.append(f"Rule '{rule_id}' is proposed, but all its cases are implemented.")
    return problems


def check_pages(suite: Suite) -> list[str]:
    """Problems of the pages: outdated blocks, wrong link targets of rules, missing includes."""
    if unlisted := {path.stem for path in suite.pages_dir.glob("*.md")} - set(suite.pages):
        return [f"Pages that the suite does not list: {', '.join(sorted(unlisted))}."]
    problems = [
        f"Page '{path.name}' is out of date: run './scripts/run reference-suite generate'."
        for path in outdated_pages(suite)
    ]
    before, after = rule_anchor(suite, "\0").split("rule-\0")
    anchor_re = re.compile(f"^{re.escape(before)}rule-(.+?){re.escape(after)}$", re.MULTILINE)
    unused = set(render_blocks(suite))
    for page in suite.pages:
        path = suite.pages_dir / f"{page}.md"
        text = path.read_text(encoding="utf-8")
        blocks = [m.group("name") for m in _BLOCK_RE.finditer(text)]
        if page in suite.chapters and f"rules-{page}" not in blocks:
            problems.append(f"Page '{path.name}' has no block 'rules-{page}'.")
        for marker in re.findall(r"<!--.*(?:generated|rules-).*", _BLOCK_RE.sub("", text)):
            problems.append(f"Page '{path.name}' has an unmatched marker '{marker}'.")
        unused -= set(blocks)
        targets = anchor_re.findall(text)
        rules = [rule_id for rule_id, rule in suite.rules.items() if rule["chapter"] == page]
        if missing := set(rules) - set(targets):
            problems.append(f"Page '{path.name}' does not state the rules {sorted(missing)}.")
        if extra := set(targets) - set(rules):
            problems.append(f"Page '{path.name}' states the unknown rules {sorted(extra)}.")
        if len(set(targets)) != len(targets):
            problems.append(f"Page '{path.name}' states a rule twice.")
        for include in re.findall(r"^`{3,}\{literalinclude\} (\S+)$", text, re.MULTILINE):
            if not (path.parent / include).resolve().is_file():
                problems.append(f"Page '{path.name}' includes a missing file '{include}'.")
    unused -= {f"rules-{chapter}" for chapter in suite.chapters}  # reported above
    problems += [f"No page has the block '{name}'." for name in sorted(unused)]
    return problems


def check_suite(suite: Suite) -> list[str]:
    """All problems that can be found without `gt4py`, except those of `check_status`."""
    return [*check_cases(suite), *check_coverage(suite), *check_pages(suite)]
