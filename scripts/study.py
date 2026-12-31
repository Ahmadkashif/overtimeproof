"""Scores for the README: the rule's printed figures, and payroll mistakes planted on purpose."""
import json
import pathlib
import sys
from fractions import Fraction as F

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from overtimeproof.cases import KINDS, make  # noqa: E402
from overtimeproof.check import MISTAKES, all_in, judge, pay_only, printed, simple  # noqa: E402
from overtimeproof.law import EXAMPLES  # noqa: E402
from overtimeproof.rule import LIMIT, BadCase, case_due, cents, num  # noqa: E402

near = lambda pair: pair[1] is not None and abs(pair[0] - pair[1]) <= F(5, 100)
dollars = [e for e in EXAMPLES if e[3] != "rate"]
out = {"figures": len(EXAMPLES), "right": sum(a == b for a, b in map(printed, EXAMPLES)), "dollar_figures": len(dollars),
       "overtimeproof": sum(near(printed(e)) for e in dollars), "all pay over all hours": sum(near(printed(e, all_in)) for e in dollars),
       "base rate": sum(near(printed(e, simple)) for e in dollars),
       "off": [[e[0], float(printed(e)[0]), float(printed(e)[1])] for e in EXAMPLES if printed(e)[0] != printed(e)[1]]}

cases = make(1400, seed=7)
right = {c["id"]: cents(case_due(c)["total"]) for c in cases}
rounded = {c["id"]: cents(case_due(c, True)["total"]) for c in cases}
flags = lambda paid: sum(len(r["short"]) + r["over"] for r in judge(cases, paid).values())
out["made_cases"], out["flags_on_right_program"], out["flags_when_rate_is_rounded"] = len(cases), flags(right), flags(rounded)

# Mistakes the tool has no name for. It should still find the short pay.
over = lambda c: [max(F(0), num(w["hours"]) - LIMIT) for w in c["weeks"]]
unnamed = {
    "overtime starts at 44 hours": lambda c: pay_only(c) + sum(w["rate"] / 2 * max(F(0), w["hours"] - 44) for w in case_due(c)["weeks"]),
    "part hours of overtime dropped": lambda c: pay_only(c) + sum(w["extra"] * (int(o) / o if o else 0) for w, o in zip(case_due(c)["weeks"], over(c))),
    "overtime at 1.4 times": lambda c: pay_only(c) + case_due(c)["extra"] * F(4, 5),
    "regular rate cut down to whole dollars": lambda c: pay_only(c) + sum(max(F(0), w["extra"] - (w["rate"] - int(w["rate"])) / 2 * w["over"]) for w in case_due(c)["weeks"]),
    "overtime stops after 50 hours": lambda c: pay_only(c) + sum(w["extra"] * min(o, 10) / o if o else 0 for w, o in zip(case_due(c)["weeks"], over(c))),
}
rows = []
for label, f, named in [(k, v, True) for k, v in MISTAKES.items()] + [(k, v, False) for k, v in unnamed.items()]:
    paid, really = {}, set()
    for c in cases:
        try:
            v = cents(f(c))
        except BadCase:
            v = right[c["id"]]
        paid[c["id"]] = v
        if v < min(right[c["id"]], rounded[c["id"]]) - F(5, 100):
            really.add(c["id"])
    got = judge(cases, paid)
    found = {t[0]["id"] for r in got.values() for t in r["short"]}
    rows.append({"mistake": label, "has_a_name": named, "short": len(really), "found": len(found & really), "false": len(found - really),
                 "kinds_short": sum(bool(r["short"]) for r in got.values()), "kinds_named_right": sum(r.get("mistake") == label for r in got.values()),
                 "kinds_named": sum(r.get("mistake") is not None for r in got.values())})
out["planted"] = rows
(ROOT / "study" / "scores.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: v for k, v in out.items() if k != "planted"}))
for r in rows:
    print(r)
