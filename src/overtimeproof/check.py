"""Compares a payroll program's totals with what the rule requires."""
from fractions import Fraction as F

from .cases import KINDS
from .rule import LIMIT, BadCase, case_due, cents, num


def swap(case, change):
    """The same case with each pay item changed by `change` (which returns an item)."""
    return {**case, "weeks": [{**w, "pay": [change(i) for i in w["pay"]]} for w in case["weeks"]]}


def outside(*kinds):
    return lambda i: {"kind": "not_worked", "amount": i["amount"]} if i["kind"] in kinds else i


def pay_only(case):
    """All pay before any legal overtime extra."""
    d = case_due(case)
    return d["total"] - d["extra"]


def find(week, kind):
    """The first pay item of a kind. BadCase if there is none, so a mistake that cannot apply is skipped."""
    for i in week["pay"]:
        if i["kind"] == kind:
            return i
    raise BadCase(f"no {kind}")


def long_sum(case):
    """How much of a longer bonus is paid for these weeks."""
    if not case.get("bonus"):
        return F(0)
    b = case["bonus"]
    return num(b["amount"]) * (F(12, 52) * len(case["weeks"]) if b["spread"] == "month" else 1)


def bonus_left_out(case):
    short = {k: v for k, v in case.items() if k != "bonus"}
    return case_due(swap(short, outside("bonus", "flat_sum")))["total"] + long_sum(case)


def first_rate(case):
    """Overtime at the first job's rate."""
    return pay_only(case) + sum(max(F(0), num(w["hours"]) - LIMIT) * num(find(w, "hourly")["rate"]) / 2 for w in case["weeks"])


def by_40(case):
    """Salary overtime from the salary divided by 40."""
    total = F(0)
    for w in case["weeks"]:
        s = find(w, "salary")
        weekly = case_due({"weeks": [{"hours": 40, "pay": [{**s, "covers": 40}]}]})["total"]
        other = sum(num(i["amount"]) for i in w["pay"] if i is not s)
        total += weekly + other + max(F(0), num(w["hours"]) - LIMIT) * weekly / 40 * F(3, 2)
    return total


def averaged(case):
    """Overtime only when the hours over all the weeks average above 40."""
    hours, n = sum(num(w["hours"]) for w in case["weeks"]), len(case["weeks"])
    p = pay_only(case)
    return p + max(F(0), hours - LIMIT * n) * (p / hours) / 2 if hours else p


def credited(case):
    """Holiday pay or a flat sum used up against overtime."""
    d = case_due(swap(case, outside("not_worked", "flat_sum")))
    used = sum(num(i["amount"]) for w in case["weeks"] for i in w["pay"] if i["kind"] in ("not_worked", "flat_sum"))
    return d["total"] - min(d["extra"], used)


MISTAKES = {
    "leaves the bonus out of the overtime rate": bonus_left_out,
    "pays no overtime": pay_only,
    "uses the first job's rate for overtime": first_rate,
    "divides every salary by 40 hours": by_40,
    "averages hours over the pay period": averaged,
    "uses holiday pay or a flat sum up against overtime": credited,
    "ignores the hourly guarantee": lambda c: case_due(swap(c, lambda i: {k: v for k, v in i.items() if k != "guarantee"}))["total"],
    "counts a small weekend premium as overtime pay": lambda c: case_due(swap(c, lambda i: {**i, "for": "over_8"} if i["kind"] == "premium" else i))["total"],
}


def name_mistake(cases, paid, tolerance):
    """The one listed mistake that explains every one of these totals, or None."""
    for label, f in MISTAKES.items():
        try:
            if all(abs(f(c) - paid[c["id"]]) <= tolerance for c in cases):
                return label
        except BadCase:
            continue
    return None


def judge(cases, paid, tolerance=F(5, 100)):
    """One row per kind of case. `paid` maps case id to the program's total, or None if it gave none."""
    rows = {}
    for c in cases:
        kind = c.get("kind", "other")
        what, section = KINDS.get(kind, ("Your own cases", "778"))
        row = rows.setdefault(kind, {"what": what, "section": section, "cases": 0, "short": [], "over": 0, "none": 0, "owed": F(0)})
        row["cases"] += 1
        got = paid.get(c["id"])
        if got is None:
            row["none"] += 1
            continue
        # exact, or with the regular rate cut to cents first as the rule's own examples do: either is fine
        low, high = sorted((case_due(c)["total"], case_due(c, rounded=True)["total"]))
        if got < low - tolerance:
            row["short"].append((c, got, low))
            row["owed"] += low - got
        elif got > high + tolerance:
            row["over"] += 1
    for row in rows.values():
        if row["short"]:
            row["mistake"] = name_mistake([c for c, _, _ in row["short"]], paid, tolerance)
            # the easiest case to look at: the fewest weeks, then the fewest hours
            row["example"] = min(row["short"], key=lambda t: (len(t[0]["weeks"]), sum(num(w["hours"]) for w in t[0]["weeks"])))
    return rows


def simple(case):
    """Baseline: time and a half on the base rate, everything else added on top."""
    total = F(0)
    for w in case["weeks"]:
        d = case_due({"weeks": [w]})
        i = w["pay"][0]
        if i["kind"] == "salary":
            rate = case_due({"weeks": [{"hours": 40, "pay": [{**i, "covers": 40}]}]})["total"] / 40
        else:
            rate = num(i["rate"]) if i["kind"] == "hourly" else num(i["amount"]) / num(i["hours"])
        total += d["total"] - d["extra"] + max(F(0), num(w["hours"]) - LIMIT) * rate / 2
    return total + long_sum(case)


def all_in(case):
    """Stronger baseline: divide all pay by all hours, whatever the pay is for, and add half of that for overtime."""
    total = F(0)
    for w in case["weeks"]:
        p = pay_only({"weeks": [w]})
        p, h = p + long_sum(case) / len(case["weeks"]), num(w["hours"])
        total += p + max(F(0), h - LIMIT) * p / h / 2
    return total


def printed(example, method=None):
    """(what the rule prints, what a method gives) for one of its examples, to the cent."""
    _, _, case, what, amount = example
    if method:
        v = method(case) if what == "total" else method(case) - pay_only(case) if what == "extra" else None
        return F(amount), None if v is None else cents(v)
    weeks = case_due(case, rounded=True)["weeks"]
    return F(amount), cents(weeks[0]["rate"]) if what == "rate" else sum(cents(w[what]) for w in weeks)
