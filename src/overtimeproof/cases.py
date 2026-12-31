"""Makes test cases, each built around one rule that payroll code gets wrong."""
import random

from .law import H, P, prem

# key: (what it tests, section)
KINDS = {
    "plain": ("Overtime at one hourly rate", "778.110(a)"),
    "bonus": ("A promised bonus raises the overtime rate", "778.110(b)"),
    "two_rates": ("Two jobs at different rates in one week", "778.115"),
    "piecework": ("Piecework with paid waiting time", "778.111(a)"),
    "guarantee": ("Piecework that falls below an hourly guarantee", "778.111(b)"),
    "salary_35": ("A salary for fewer than 40 hours", "778.113(a)"),
    "salary_month": ("A monthly salary", "778.113(b)"),
    "salary_all": ("A salary for all hours, plus a bonus", "778.114"),
    "two_weeks": ("A short week next to a long one", "778.104"),
    "long_bonus": ("A bonus earned over several weeks", "778.209"),
    "holiday_pay": ("Holiday pay for a day not worked", "778.219"),
    "small_premium": ("A weekend premium under time and a half", "778.203"),
    "flat_sum": ("A flat sum for weekend work", "778.310"),
    "holiday_premium": ("Time and a half already paid on a holiday", "778.219(b)"),
}


def make(count, seed=1):
    """`count` cases, taken in turn from each kind. About one in six has no overtime."""
    rng, out = random.Random(seed), []
    money = lambda lo, hi: f"{rng.randint(lo * 20, hi * 20) / 20:.2f}"
    for i in range(count):
        kind = list(KINDS)[i % len(KINDS)]
        h = rng.choice([36, 40]) if rng.random() < 0.17 else rng.choice([41, 42, 43.5, 44, 45.25, 46, 48, 50, 52.5, 55, 60])
        r, bonus = money(12, 40), rng.randint(3, 40) * 10
        week = lambda hours, *pay: {"hours": hours, "pay": list(pay)}
        case = {"id": f"{kind}-{i // len(KINDS) + 1}", "kind": kind}
        if kind == "plain":
            weeks = [week(h, H(h, r))]
        elif kind == "bonus":
            weeks = [week(h, H(h, r), P("bonus", bonus, name=rng.choice(["attendance bonus", "production bonus", "safety bonus"])))]
        elif kind == "two_rates":
            a = rng.choice([8, 12, 20, 25])
            weeks = [week(h, H(a, r), H(h - a, f"{float(r) + rng.choice([-3, 2, 5, 9]):.2f}"))]
        elif kind == "piecework":
            weeks = [week(h, P("piecework", rng.randint(500, 1500), hours=h - 4), H(4, "12.00"))]
        elif kind == "guarantee":
            weeks = [week(h, P("piecework", round(float(r) * h * 0.8), hours=h, guarantee=r))]
        elif kind == "salary_35":
            h = max(h, 41)      # with no overtime, hours past 35 are owed by contract, not by this rule (778.322)
            weeks = [week(h, P("salary", rng.randint(60, 140) * 10, covers=rng.choice([35, 37.5])))]
        elif kind == "salary_month":
            weeks = [week(h, P("salary", rng.randint(26, 60) * 100, covers=40, per=rng.choice(["month", "half_month"])))]
            if weeks[0]["pay"][0]["per"] == "half_month":
                weeks[0]["pay"][0]["amount"] //= 2
        elif kind == "salary_all":
            weeks = [week(h, P("salary", rng.randint(70, 160) * 10, covers="all"), P("bonus", bonus, name="productivity bonus"))]
        elif kind == "two_weeks":
            weeks = [week(76 - h if h > 40 else 34, H(76 - h if h > 40 else 34, r)), week(h, H(h, r))]
        elif kind == "long_bonus":
            hs = [rng.choice([38, 40, 44, 46, 50]) for _ in range(4)]
            weeks = [week(x, H(x, r)) for x in hs]
            case["bonus"] = {"amount": bonus * 4, "spread": rng.choice(["weeks", "hours"])}
        elif kind == "holiday_pay":
            weeks = [week(h, H(h, r), P("not_worked", round(8 * float(r), 2), name="holiday pay"))]
        elif kind == "small_premium":
            weeks = [week(h, H(h, r), prem(rng.choice([4, 6, 8]), r, rng.choice(["2.00", "3.00", "4.00"]), "weekend"))]
        elif kind == "flat_sum":
            weeks = [week(h, H(h, r), P("flat_sum", rng.choice([50, 75, 100, 150]), name="flat Sunday payment"))]
        else:
            weeks = [week(h, H(h, r), prem(rng.choice([4, 8, 9]), r, f"{float(r) / 2:.3f}", "holiday"))]
        case["weeks"] = weeks
        out.append(case)
    return out
