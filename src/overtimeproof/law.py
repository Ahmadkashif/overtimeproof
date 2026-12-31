"""The worked figures printed in 29 CFR part 778, as cases. Facts and amounts only, in our own words."""


def H(h, r):
    return {"kind": "hourly", "hours": h, "rate": r}


def P(kind, amount, **k):
    return {"kind": kind, "amount": amount, **k}


def prem(h, r, e, f):
    return {"kind": "premium", "hours": h, "rate": r, "extra": e, "for": f}


def one(hours, *pay):
    return {"weeks": [{"hours": hours, "pay": list(pay)}]}


S600 = P("salary", 600, covers="all")
# section, facts, case, what the rule prints (total, extra or rate), amount
EXAMPLES = [
    ("778.110(a)", "46 hours at $12", one(46, H(46, 12)), "total", "588"),
    ("778.110(b)", "46 hours at $12 and a $46 production bonus", one(46, H(46, 12), P("bonus", 46)), "total", "637"),
    ("778.111(a)", "50 hours: $491 of piecework and 4 waiting hours at $8", one(50, P("piecework", 491, hours=46), H(4, 8)), "total", "575.30"),
    ("778.111(b)", "46 hours of piecework, $491, guaranteed $11 an hour", one(46, P("piecework", 491, hours=46, guarantee=11)), "total", "539"),
    ("778.113(a)", "$350 salary for 35 hours", one(35, P("salary", 350, covers=35)), "rate", "10"),
    ("778.113(a)", "$375 salary for 40 hours", one(40, P("salary", 375, covers=40)), "rate", "9.38"),
    ("778.113(b)", "$1,560 a month for 40 hours a week", one(40, P("salary", 1560, covers=40, per="month")), "rate", "9"),
    ("778.113(b)", "$780 twice a month for 40 hours a week", one(40, P("salary", 780, covers=40, per="half_month")), "rate", "9"),
    ("778.114(b)(1)", "$600 salary for all hours, 37.5 hours", one("37.5", S600), "total", "600"),
    ("778.114(b)(1)", "$600 salary for all hours, 44 hours", one(44, S600), "total", "627.28"),
    ("778.114(b)(1)", "$600 salary for all hours, 50 hours", one(50, S600), "total", "660"),
    ("778.114(b)(1)", "$600 salary for all hours, 48 hours", one(48, S600), "total", "650"),
    ("778.114(b)(2)", "$600 salary, $20 night pay, 37.5 hours", one("37.5", S600, P("bonus", 20)), "total", "620"),
    ("778.114(b)(2)", "$600 salary, $20 night pay, 48 hours", one(48, S600, P("bonus", 20)), "total", "671.68"),
    ("778.114(b)(3)", "$600 salary, $100 bonus, 37.5 hours", one("37.5", S600, P("bonus", 100)), "total", "700"),
    ("778.114(b)(3)", "$600 salary, $100 bonus, 48 hours", one(48, S600, P("bonus", 100)), "total", "758.32"),
    ("778.120(a)", "$416 monthly commission, 48-hour week", {**one(48, H(48, 0)), "bonus": {"amount": 416, "spread": "month"}}, "extra", "8"),
    ("778.120(a)", "$384 commission over weeks of 44, 40, 44 and 48 hours",
     {"weeks": [{"hours": h, "pay": [H(h, 0)]} for h in (44, 40, 44, 48)], "bonus": {"amount": 384, "spread": "weeks"}}, "extra", "16.72"),
    ("778.120(b)", "$192 commission over two 48-hour weeks, by the hour",
     {"weeks": [{"hours": 48, "pay": [H(48, 0)]}] * 2, "bonus": {"amount": 192, "spread": "hours"}}, "extra", "16"),
    ("778.205", "56 hours at $12, with $18 on Sunday and a holiday", one(56, H(56, 12), prem(8, 12, 6, "weekend"), prem(8, 12, 6, "holiday")), "total", "768"),
    ("778.219(a)(1)", "50 hours at $12 and $576 for a vacation not taken", one(50, H(50, 12), P("not_worked", 576)), "extra", "60"),
    ("778.219(a)(2)", "50 hours at $12 and $96 idle holiday pay", one(50, H(50, 12), P("not_worked", 96)), "extra", "60"),
    ("778.219(b)(1)", "50 hours at $12, 9 of them on a holiday at $18", one(50, H(50, 12), prem(9, 12, 6, "holiday")), "extra", "6"),
    ("778.219(b)(2)", "50 hours at $12, 9 of them on a holiday at $24", one(50, H(50, 12), prem(9, 12, 12, "holiday")), "total", "708"),
    ("778.220(b)", "42 hours at $12 and $24 show-up pay", one(42, H(42, 12), P("not_worked", 24)), "extra", "12"),
    ("778.221(b)", "43 hours at $12, $18 of overtime premium, $18 minimum call-back pay",
     one(43, H(43, 12), prem(3, 12, 6, "over_8"), P("not_worked", 18)), "extra", "0"),
    ("778.302(b)", "45 hours at $5", one(45, H(45, 5)), "total", "237.50"),
    ("778.302(b)", "35 hours at $5", one(35, H(35, 5)), "total", "175"),
    ("778.311(b)", "48 hours at $5, with $17.50 of true premium and $45 for a special job that took 2 hours",
     one(48, H(46, 5), P("flat_sum", 45), H(2, 0), prem(7, 5, "2.5", "over_8")), "total", "297.92"),
    ("778.313(b)", "48 hours on a day-task plan, $305 owed, $5 of it true premium", one(48, P("piecework", 300, hours=48), prem(2, 5, "2.5", "over_8")), "total", "325"),
    ("778.322", "$200 salary for 35 hours, 41 worked", one(41, P("salary", 200, covers=35)), "total", "237.12"),
    ("778.325", "$275 salary for 55 hours", one(55, P("salary", 275, covers=55)), "rate", "5"),
    ("778.325", "$275 salary for 50 hours", one(50, P("salary", 275, covers=50)), "rate", "5.50"),
    ("778.326", "50 hours at $5", one(50, H(50, 5)), "total", "275"),
    ("778.326", "45 hours at $6", one(45, H(45, 6)), "total", "285"),
    ("778.327(b)", "50 hours at $6", one(50, H(50, 6)), "total", "330"),
    ("778.327(b)", "42 hours at $7.65", one(42, H(42, "7.65")), "total", "328.95"),
    ("778.411", "60 hours at $5, the highest weekly guarantee", one(60, H(60, 5)), "total", "350"),
    ("778.413", "50 hours at $5, guaranteed", one(50, H(50, 5)), "total", "275"),
    ("778.501", "Six 8-hour days at $50 a day under a split-day plan", one(48, P("piecework", 300, hours=48)), "rate", "6.25"),
    ("778.502(c)(2)", "$300 a week for all hours, 45 hours", one(45, P("salary", 300, covers="all")), "total", "316.85"),
    ("778.502(c)(3)", "$300 a week for all hours, 50 hours", one(50, P("salary", 300, covers="all")), "total", "330"),
]
