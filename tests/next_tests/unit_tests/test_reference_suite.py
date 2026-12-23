# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import doctest
import pathlib

import pytest

from next_tests import reference_suite as core


TABLES = """
[[rule]]
id = "add"
chapter = "ops"
title = "`+` adds"

[[rule]]
id = "or"
chapter = "ops"
title = "a | b"
no_reject = "every operand is valid"
"""

PAGE = """# Operators

<!-- generated: rules-ops -->
<!-- end generated: rules-ops -->

(rule-add)=
(rule-or)=
"""

INDEX = "<!-- generated: rules-all -->\n<!-- end generated: rules-all -->\n"

LICENSE = "# Some Framework\n#\n# Copyright\n\n"


def make_suite(path: pathlib.Path, tables: str = TABLES, cases=None, **kwargs) -> core.Suite:
    if cases is None:
        cases = {
            "ops/add": "# rule: add\n# expect: accept\n",
            "ops/add_bool": "# rule: add\n# expect: reject\n",
            "ops/or": "# rule: or\n# expect: undefined\n",
        }
    pages = path / "pages"
    pages.mkdir()
    (pages / "tables.toml").write_text(tables)
    (pages / "index.md").write_text(INDEX)
    (pages / "ops.md").write_text(PAGE)
    for case_id, text in cases.items():
        file = path / "cases" / f"{case_id}.py"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
    return core.Suite(
        name="test", cases_dir=path / "cases", pages_dir=pages, chapters=("ops",), **kwargs
    )


def test_docstring_examples():
    assert doctest.testmod(core).failed == 0


@pytest.mark.parametrize("prefix", ["", LICENSE])
def test_split_header(prefix):
    header, source = core.split_header(prefix + "# rule: add\n# expect: accept\n\n# A comment\nx\n")
    assert header == {"rule": "add", "expect": "accept"}
    assert source == "\n# A comment\nx\n"


@pytest.mark.parametrize(
    "header, message",
    [
        ("# rule: add\n", "missing keys: expect"),
        ("# rule: add\n# rule: add\n", "'rule' is given twice"),
        ("# rule: add\n# expect: maybe\n", "'expect' must be one of"),
        ("# rule: add\n# expect: accept\n# color: red\n", "unknown keys: color"),
        ("# rule: add\n# expect: accept\n# status: proposed\n", "unknown keys: status"),
        ("# rule: add\n# expect: accept\n# Color: red\n", "Not a header line: '# Color: red'"),
    ],
)
def test_invalid_header(tmp_path, header, message):
    suite = make_suite(tmp_path, cases={"ops/bad": header})
    with pytest.raises(ValueError, match=f"Case 'ops/bad': .*{message}"):
        suite.cases


def test_extra_header_keys(tmp_path):
    text = "# rule: add\n# expect: accept\n# requires: field\n"
    suite = make_suite(tmp_path, cases={"ops/add": text}, header_keys=("requires",))
    assert suite.cases["ops/add"].extra == {"requires": "field"}


def test_proposed_case(tmp_path):
    text = "# rule: add\n# expect: reject\n# status: proposed\n# tracking: #12\n"
    suite = make_suite(
        tmp_path,
        cases={
            "ops/add": text + "# symptoms: accepted; TypeError: no \\d\n",
            "ops/no_symptoms": text,
        },
        has_status=True,
    )
    case = core.load_case(suite, suite.cases_dir / "ops" / "add.py")
    assert case.deviation == core.Deviation("#12", ("accepted", r"TypeError: no \d"))
    assert suite.deviation(case, "any") == case.deviation
    with pytest.raises(ValueError, match="'symptoms' goes with"):
        core.load_case(suite, suite.cases_dir / "ops" / "no_symptoms.py")


@pytest.mark.parametrize("tracking", ["#12", "draft:scan-start"])
def test_valid_tracking(tracking):
    core.check_tracking(tracking)
    assert tracking.removeprefix("draft:") in core.format_tracking(tracking)


@pytest.mark.parametrize("tracking", ["12", "draft:", "draft:Scan", "issue-drafts/01-a.md"])
def test_invalid_tracking(tracking):
    with pytest.raises(ValueError, match="neither"):
        core.check_tracking(tracking)


def test_deviations(tmp_path):
    suite = make_suite(tmp_path, implementations=("a", "b"))
    (suite.cases_dir / "deviations.toml").write_text(
        "[[deviation]]\n"
        'cases = ["ops/add"]\n'
        'implementations = ["a", "b"]\n'
        'symptoms = ["TypeError: no \\\\d"]\n'
        'tracking = "#12"\n'
    )
    case = suite.cases["ops/add"]
    assert suite.deviation(case, "a") == core.Deviation("#12", (r"TypeError: no \d",))
    assert suite.deviation(case, "c") is None
    assert core.check_cases(suite) == []


DEVIATION = {
    "cases": ["ops/add"],
    "implementations": ["a"],
    "symptoms": ["TypeError"],
    "tracking": "#12",
}


def write_deviation(suite: core.Suite, **kwargs) -> None:
    lines = [f"{key} = {value!r}" for key, value in (DEVIATION | kwargs).items() if value]
    (suite.cases_dir / "deviations.toml").write_text("\n".join(["[[deviation]]", *lines]))


@pytest.mark.parametrize(
    "changes, problem",
    [
        ({"cases": ["ops/gone"]}, "Deviation of 'a' on an unknown case 'ops/gone'."),
        ({"implementations": ["c"]}, "Deviation of an unknown implementation 'c'."),
        (
            {"symptoms": ["accepted"]},
            "Case 'ops/add' has the symptom 'accepted', but expects 'accept'.",
        ),
    ],
)
def test_check_deviations(tmp_path, changes, problem):
    suite = make_suite(tmp_path, implementations=("a",))
    write_deviation(suite, **changes)
    assert core.check_cases(suite) == [problem]


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"tracking": None}, "missing keys: tracking"),
        ({"symptom": "TypeError"}, "unknown keys: symptom"),
        ({"cases": ["ops/add", "ops/add"]}, "two deviations of implementation 'a'"),
    ],
)
def test_invalid_deviations(tmp_path, changes, message):
    suite = make_suite(tmp_path, implementations=("a",))
    write_deviation(suite, **changes)
    with pytest.raises(ValueError, match=message):
        suite.deviations


@pytest.mark.parametrize(
    "symptoms, message",
    [
        ((), "at least one symptom"),
        (("",), "Invalid symptom ''"),
        (("Type Error",), "Invalid symptom"),
        (("TypeError:x",), "Invalid symptom"),
        (("TypeError: (",), "Invalid pattern"),
    ],
)
def test_invalid_symptoms(symptoms, message):
    with pytest.raises(ValueError, match=message):
        core.Deviation("#12", symptoms)


def test_accepted_is_only_a_missing_exception():
    with pytest.raises(pytest.fail.Exception, match="timeout"):
        with core.known_deviation(core.Deviation("#12", ("accepted",))):
            pytest.fail("timeout")


def test_known_deviation_replaces_the_recorded_failure():
    deviation = core.Deviation("#12", ("accepted", r"TypeError: no \d"))
    with pytest.raises(core.KnownDeviation, match="#12: TypeError: no 3"):
        with core.known_deviation(deviation):
            raise TypeError("no 3")
    with pytest.raises(core.KnownDeviation, match="DID NOT RAISE"):
        with core.known_deviation(deviation), pytest.raises(ValueError):
            pass


@pytest.mark.parametrize(
    "deviation", [None, core.Deviation("#12", (r"TypeError: no \d", "ValueError"))]
)
def test_known_deviation_keeps_other_failures(deviation):
    with pytest.raises(TypeError, match="other"):
        with core.known_deviation(deviation):
            raise TypeError("other")


def test_render_table_escapes_and_pads():
    assert core.render_table(["A", "Long"], [["a|b", "c"]]) == (
        "| A    | Long |\n| ---- | ---- |\n| a\\|b | c    |\n"
    )


@pytest.mark.parametrize(
    "links, link, anchor",
    [
        ("sphinx", "{ref}`add <rule-add>`", "(rule-add)="),
        ("github", "[add](ops.md#rule-add)", '<a id="rule-add"></a>'),
    ],
)
def test_rule_links(tmp_path, links, link, anchor):
    suite = make_suite(tmp_path, links=links)
    assert core.rule_link(suite, "add") == link
    assert core.rule_anchor(suite, "add") == anchor


def test_rule_index(tmp_path):
    tables = TABLES.replace('title = "`+` adds"', 'title = "adds"\npending = "D1"')
    blocks = core.render_blocks(
        make_suite(tmp_path, tables, extra_blocks=lambda suite: {"x": suite.name})
    )
    assert blocks.keys() == {"rules-all", "rules-ops", "x"}
    assert "adds; pending decision" in blocks["rules-ops"]


def test_pages(tmp_path):
    suite = make_suite(tmp_path)
    page = suite.pages_dir / "ops.md"
    assert core.check_pages(suite) == [
        f"Page '{name}' is out of date: run './scripts/run reference-suite generate'."
        for name in ("index.md", "ops.md")
    ]
    assert core.outdated_pages(suite, write=True) == [suite.pages_dir / "index.md", page]
    assert "a \\| b" in page.read_text()
    assert core.check_suite(suite) == []

    text = page.read_text().replace("(rule-or)=", "(rule-xor)=")
    page.write_text(text + "\n````{literalinclude} gone.py\n````\n")
    assert core.check_pages(suite) == [
        "Page 'ops.md' does not state the rules ['or'].",
        "Page 'ops.md' states the unknown rules ['xor'].",
        "Page 'ops.md' includes a missing file 'gone.py'.",
    ]


@pytest.mark.parametrize(
    "old, new, problems",
    [
        ("<!-- generated: rules-ops", "<!-- generatd: rules-ops", ["no block"] + 2 * ["unmatched"]),
        (
            "<!-- end generated: rules-ops",
            "<!-- end generated: rules-op",
            ["no block"] + 2 * ["unmatched"],
        ),
        ("generated: rules-ops", "generated: rules-all", ["no block"]),
    ],
)
def test_misspelt_block(tmp_path, old, new, problems):
    suite = make_suite(tmp_path)
    page = suite.pages_dir / "ops.md"
    page.write_text(PAGE.replace(old, new))
    core.outdated_pages(suite, write=True)
    found = core.check_pages(suite)
    assert len(found) == len(problems)
    assert all(problem in message for problem, message in zip(problems, found))


def test_unused_block(tmp_path):
    suite = make_suite(tmp_path, extra_blocks=lambda suite: {"x": "y"})
    core.outdated_pages(suite, write=True)
    assert core.check_pages(suite) == ["No page has the block 'x'."]


def test_case_in_an_unexpected_place(tmp_path):
    suite = make_suite(tmp_path)
    nested = suite.cases_dir / "ops" / "more"
    nested.mkdir()
    (nested / "add.py").write_text("# rule: add\n# expect: accept\n")
    with pytest.raises(ValueError, match="File 'ops/more/add.py' is not matched by"):
        suite.cases


def test_unlisted_page(tmp_path):
    suite = make_suite(tmp_path)
    (suite.pages_dir / "new.md").write_text("")
    assert core.check_pages(suite) == ["Pages that the suite does not list: new."]


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("title", "titel", "missing keys: title"),
        ("no_reject", "no_rejct", "unknown keys: no_rejct"),
    ],
)
def test_invalid_rule_keys(tmp_path, old, new, message):
    with pytest.raises(ValueError, match=message):
        make_suite(tmp_path, TABLES.replace(old, new)).rules


def test_extra_rule_keys(tmp_path):
    tables = TABLES + 'category = "x"\n'
    assert make_suite(tmp_path, tables, rule_keys=("category",)).rules["or"]["category"] == "x"


def test_check_cases(tmp_path):
    tables = TABLES + '[[rule]]\nid = "z"\nchapter = "other"\ntitle = "z"\n'
    cases = {"ops/z": "# rule: z\n# expect: accept\n", "ops/y": "# rule: y\n# expect: accept\n"}
    suite = make_suite(tmp_path, tables, cases)
    with pytest.raises(ValueError, match="unknown chapter 'other'"):
        suite.rules
    suite = core.Suite("test", suite.cases_dir, suite.pages_dir, ("ops", "other"))
    assert core.check_cases(suite) == [
        "Case 'ops/y' names an unknown rule 'y'.",
        "Case 'ops/z' shows a rule of the chapter 'other'.",
    ]
    suite = core.Suite(
        "test", suite.cases_dir, suite.pages_dir, ("ops", "other"), cross_chapters=("other",)
    )
    assert core.check_cases(suite) == ["Case 'ops/y' names an unknown rule 'y'."]


def test_check_coverage(tmp_path):
    suite = make_suite(tmp_path, cases={"ops/or": "# rule: or\n# expect: reject\n"})
    assert core.check_coverage(suite) == [
        "Rule 'add' has no accepting case and no 'no_accept'.",
        "Rule 'add' has no rejecting case and no 'no_reject'.",
        "Rule 'or' has no accepting case and no 'no_accept'.",
        "Rule 'or' has rejecting cases, but also 'no_reject'.",
    ]


def test_check_coverage_of_values(tmp_path):
    cases = {
        "ops/add": "# rule: add\n# expect: accept\n",
        "ops/or": "# rule: or\n# expect: accept\n",
    }
    suite = make_suite(tmp_path, cases=cases, value_chapters=("ops",))
    assert core.check_coverage(suite) == [
        "Rule 'or' is on values, but has rejecting cases or 'no_reject'."
    ]


def test_check_status(tmp_path):
    tables = """
[[rule]]
id = "a"
chapter = "ops"
title = "a"
status = "implemented"

[[rule]]
id = "b"
chapter = "ops"
title = "b"
status = "proposed"
tracking = "#1"
"""
    cases = {
        "ops/a": "# rule: a\n# expect: accept\n# status: proposed\n# tracking: #1\n"
        "# symptoms: TypeError\n",
        "ops/b": "# rule: b\n# expect: accept\n# status: implemented\n",
    }
    suite = make_suite(tmp_path, tables, cases, has_status=True)
    implemented = "Rule 'a' is implemented, with proposed cases: ['ops/a']."
    assert core.check_status(suite) == [
        implemented,
        "Rule 'b' is proposed, but all its cases are implemented.",
    ]
    assert core.check_status(suite, other_evidence=["b"]) == [implemented]


def test_duplicate_rule(tmp_path):
    with pytest.raises(ValueError, match="Rule 'add' is defined twice"):
        make_suite(tmp_path, TABLES + TABLES).rules
