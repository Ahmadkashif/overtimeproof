import json
import re
import sys
from fractions import Fraction as F

import pytest

from overtimeproof import cli
from overtimeproof.cases import KINDS, make
from overtimeproof.check import MISTAKES, judge, printed
from overtimeproof.law import EXAMPLES, H, P, one, prem
from overtimeproof.rule import BadCase, case_due, cents


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: f"{e[0]} {e[1]}")
def test_figures_printed_in_the_rule(example):
    want, got = printed(example)
    if example[0] == "778.502(c)(2)":
        # $300 / 45 = $6.67, half is $3.335, times 5 is $16.68. The rule prints $16.85 more, not $16.68.
        assert (want, got) == (F("316.85"), F("316.68"))
    else:
        assert got == want


def total(case):
    return case_due(case)["total"]


def test_each_week_stands_alone():
    two = {"weeks": [{"hours": 30, "pay": [H(30, 10)]}, {"hours": 50, "pay": [H(50, 10)]}]}
    assert total(two) == 300 + 550


def test_premium_only_counts_when_it_qualifies():
    assert case_due(one(48, H(48, 20), prem(8, 20, 10, "weekend")))["extra"] == 0
    small = case_due(one(48, H(48, 20), prem(8, 20, 9, "weekend")))
    assert small["extra"] == F(48 * 20 + 72, 48) / 2 * 8          # under time and a half: raises the rate, no credit
    assert case_due(one(48, H(48, 20), prem(8, 20, 9, "over_8")))["extra"] == 80 - 72


def test_money_not_for_hours_never_pays_for_overtime():
    base = case_due(one(50, H(50, 12)))
    more = case_due(one(50, H(50, 12), P("not_worked", 5000)))
    assert more["extra"] == base["extra"] == 60 and more["total"] == base["total"] + 5000


def test_a_large_premium_leaves_nothing_owed_but_is_not_taken_back():
    d = case_due(one(41, H(41, 10), prem(10, 10, 20, "holiday")))
    assert d["extra"] == 0 and d["total"] == 410 + 200


def test_no_overtime_at_or_under_40_hours():
    for h in (0, 1, "39.99", 40):
        assert case_due(one(h, H(h, 15), P("bonus", 100)))["extra"] == 0
    assert case_due(one("40.01", H("40.01", 15)))["extra"] > 0


def test_more_pay_or_hours_never_lowers_the_total():
    for c in make(420, seed=5):
        before = total(c)
        c["weeks"][0]["pay"].append(P("bonus", 25))
        assert total(c) >= before + 25


@pytest.mark.parametrize("bad", [
    {}, {"weeks": []}, one(46, H(40, 12)), one(200, H(200, 12)), one(-1, H(-1, 12)), one("x", H(1, 1)), one(40, {"kind": "tips", "amount": 4}),
    one(40, {"kind": "hourly", "hours": 40}), one(41, P("salary", 500, covers=0)), one(41, P("salary", 500, covers=40), P("salary", 5, covers=40)),
    one(41, H(1, 9), P("salary", 500, covers=40)), one(40, H(40, 9), prem(41, 9, 5, "over_8")), one(40, H(40, 9), prem(4, 9, 5, "night")),
    {**one(40, H(40, 9)), "bonus": {"amount": 5, "spread": "year"}}, one(40, H(40, "nan"))])
def test_bad_cases_are_refused(bad):
    with pytest.raises(BadCase):
        case_due(bad)


def test_a_right_program_is_never_flagged():
    cases = make(700, seed=3)
    for rounded in (False, True):
        paid = {c["id"]: cents(case_due(c, rounded)["total"]) for c in cases}
        assert all(not r["short"] and not r["over"] for r in judge(cases, paid).values())


@pytest.mark.parametrize("label", MISTAKES)
def test_usual_mistakes_are_named(label):
    cases, paid = make(700, seed=3), {}
    for c in cases:
        try:
            paid[c["id"]] = cents(MISTAKES[label](c))
        except BadCase:
            paid[c["id"]] = cents(total(c))
    assert label in {r.get("mistake") for r in judge(cases, paid).values() if r["short"]}


def test_an_unknown_mistake_is_found_but_not_given_a_name():
    cases = make(700, seed=3)
    paid = {c["id"]: total(c) - case_due(c)["extra"] / 5 for c in cases}
    rows = judge(cases, paid)
    assert all(r["short"] and r["mistake"] is None for r in rows.values())


def test_cases_are_repeatable_and_cover_every_kind():
    assert make(100, 4) == make(100, 4) != make(100, 5)
    assert {c["kind"] for c in make(len(KINDS))} == set(KINDS)


def test_run_and_check(tmp_path, capsys):
    good = tmp_path / "good.py"
    good.write_text("import json,sys\nfrom overtimeproof.rule import case_due\nprint('id,total')\n"
                    "for c in json.load(sys.stdin): print(f\"{c['id']},{float(case_due(c)['total']):.2f}\")\n")
    assert cli.main(["run", "--count", "56", "--", sys.executable, str(good)]) == 0
    crash = tmp_path / "crash.py"
    crash.write_text("raise SystemExit('no such rate')")
    assert cli.main(["run", "--count", "14", "--", sys.executable, str(crash)]) == 2
    assert "no such rate" in capsys.readouterr().err
    cases, totals = tmp_path / "c.json", tmp_path / "t.csv"
    cases.write_text(json.dumps([{**one(46, H(46, 12), P("bonus", 46)), "id": "a"}, {**one(40, H(40, 12)), "id": "b"}]))
    totals.write_text('id,total\na,"$634.00"\nb,480\n')
    assert cli.main(["check", str(cases), str(totals)]) == 1
    out = capsys.readouterr().out
    assert "paid $634.00, owed $637.00" in out and "leaves the bonus out" in out
    totals.write_text("id,total\na,637\n")
    assert cli.main(["check", str(cases), str(totals)]) == 3
    totals.write_text("name\nx\n")
    assert cli.main(["check", str(cases), str(totals)]) == 2


def test_week_command_shows_the_steps(tmp_path, capsys):
    f = tmp_path / "w.json"
    f.write_text(json.dumps({"hours": 46, "pay": [H(46, 12), P("bonus", 46)]}))
    assert cli.main(["week", str(f)]) == 0
    out = capsys.readouterr().out
    assert "$598.00 / 46 hours = $13.00" in out and "total due $637.00" in out
    assert cli.main(["law"]) == 0 and "41 of 42" in capsys.readouterr().out


def test_demo_page_is_self_contained_and_escaped(tmp_path):
    out = tmp_path / "index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    html = out.read_text()
    assert not re.search(r"<script|<link|<img|url\(|https?://", html)
    assert "Not legal advice" in html and html.count('class="r"') == len(KINDS)
