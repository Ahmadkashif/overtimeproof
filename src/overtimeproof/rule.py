"""What federal overtime law requires for a case: one or more workweeks and the pay in them.

All arithmetic is in exact fractions. Section numbers are in 29 CFR part 778.

A case is {"weeks": [week, ...]} and may have a "bonus" that covers all its weeks.
A week is {"hours": 46, "pay": [item, ...]}. The items:

  hourly     hours, rate                        a job at an hourly rate
  piecework  amount, hours, guarantee (optional) piece earnings for those hours, with an hourly floor
  salary     amount, covers, per (optional)     covers: hours a week the salary pays for, or "all"
  bonus      amount                             promised or earned: counts in the regular rate
  flat_sum   amount                             a lump sum for overtime or weekend work, whatever the hours
  premium    hours, rate, extra, for            extra per hour above the normal rate
                                                for: over_8, over_40, weekend or holiday
  not_worked amount                             holiday or sick pay, minimum call-in pay, expenses, gifts

The case bonus is {"amount": 384, "spread": "weeks"}, "hours", or "month" for a monthly sum.
"""
from fractions import Fraction as F

LIMIT = 40
PER_WEEK = {"week": F(1), "month": F(12, 52), "half_month": F(24, 52)}
KINDS = {"hourly": {"hours", "rate"}, "piecework": {"amount", "hours"}, "salary": {"amount", "covers"}, "bonus": {"amount"},
         "flat_sum": {"amount"}, "premium": {"hours", "rate", "extra", "for"}, "not_worked": {"amount"}}


class BadCase(ValueError):
    pass


def num(x, what="a number"):
    try:
        v = F(str(x))
    except (ValueError, ZeroDivisionError):
        raise BadCase(f"{what} is not a number: {x!r}") from None
    if v < 0:
        raise BadCase(f"{what} is below zero: {x}")
    return v


def cents(x):
    """To the nearest cent, halves up."""
    return F(int(x * 100 + F(1, 2)), 100)


def money(x):
    return f"${float(cents(x)):,.2f}"


def plain(x):
    return f"{float(x):g}"


def hrs(x):
    return plain(x) + (" hour" if x == 1 else " hours")


def week_due(week, more=F(0), rounded=False):
    """Work out one workweek. `more` is its share of a longer bonus. `rounded` cuts the regular rate to cents first, as the rule's examples do."""
    snap = cents if rounded else (lambda x: x)
    if not isinstance(week, dict) or not isinstance(week.get("pay"), list):
        raise BadCase("a week needs hours and a pay list")
    hours = num(week.get("hours"), "hours")
    if hours > 168:
        raise BadCase(f"a week has 168 hours, not {plain(hours)}")
    straight = credit = outside = F(0)
    timed, salary, steps = F(0), False, []
    for item in week["pay"]:
        kind = item.get("kind")
        if kind not in KINDS:
            raise BadCase(f"unknown kind of pay: {kind!r}")
        if missing := KINDS[kind] - set(item):
            raise BadCase(f"{kind} needs {', '.join(sorted(missing))}")
        g = {k: num(item[k], f"{kind} {k}") for k in ("amount", "hours", "rate", "extra", "guarantee") if k in item}
        if kind == "hourly":
            straight += g["hours"] * g["rate"]
            timed += g["hours"]
            steps.append(f"{hrs(g['hours'])} at {money(g['rate'])} is {money(g['hours'] * g['rate'])}")
        elif kind == "piecework":
            floor = g.get("guarantee", F(0)) * g["hours"]
            straight += max(g["amount"], floor)
            timed += g["hours"]
            steps.append(f"piece earnings {money(g['amount'])}" if g["amount"] >= floor else
                         f"piece earnings {money(g['amount'])} are raised to the guarantee, {money(floor)} (778.111(b))")
        elif kind == "salary":
            if salary:
                raise BadCase("a week can have one salary")
            if item.get("per", "week") not in PER_WEEK:
                raise BadCase("a salary is per week, half_month or month")
            salary, amount = True, g["amount"] * PER_WEEK[item.get("per", "week")]
            straight += amount
            covers = hours if item["covers"] == "all" else num(item["covers"], "salary covers")
            if not covers:
                raise BadCase("a salary must cover some hours")
            steps.append(f"salary {money(amount)} for " + ("all hours worked (778.114)" if item["covers"] == "all" else f"{hrs(covers)} (778.113)"))
            if hours > covers:
                each = snap(amount / covers)
                straight += (hours - covers) * each
                steps.append(f"{hrs(hours - covers)} the salary does not cover, at {money(each)} (778.322)")
        elif kind in ("bonus", "flat_sum"):
            straight += g["amount"]
            steps.append(f"{item.get('name') or kind.replace('_', ' ')} {money(g['amount'])} counts in the regular rate "
                         + ("(778.208)" if kind == "bonus" else "(778.310)"))
        elif kind == "premium":
            if item["for"] not in ("over_8", "over_40", "weekend", "holiday"):
                raise BadCase("a premium is for over_8, over_40, weekend or holiday")
            if g["hours"] > hours:
                raise BadCase("premium hours are more than the hours worked")
            total = g["hours"] * g["extra"]
            if item["for"] in ("weekend", "holiday") and g["extra"] * 2 < g["rate"]:
                straight += total
                steps.append(f"{item['for']} premium {money(total)} is under time and a half, so it counts in the regular rate (778.203)")
            else:
                credit += total
                steps.append(f"{item['for'].replace('_', ' ')} premium {money(total)} stays out of the rate and counts toward overtime (778.201)")
        else:
            outside += g["amount"]
            steps.append(f"{item.get('name') or 'pay for time not worked'} {money(g['amount'])} stays out of the rate and does not count toward overtime (778.216)")
    if not salary and timed != hours:
        raise BadCase(f"{hrs(hours)} worked but pay is listed for {plain(timed)}")
    if salary and timed:
        raise BadCase("salary with separate hourly or piece pay in one week is not covered")
    if more:
        straight += more
        steps.append(f"share of the longer bonus {money(more)} (778.209)")
    rate = snap(straight / hours) if hours else F(0)
    over = max(F(0), hours - LIMIT)
    half = rate / 2 * over
    extra = max(F(0), half - credit)
    if over:
        steps.append(f"regular rate {money(straight)} / {hrs(hours)} = {money(rate)}")
        steps.append(f"half of that for {hrs(over)} over 40 is {money(half)}" + (f", less {money(credit)} already paid as premium" if credit else ""))
    return {"hours": hours, "rate": rate, "over": over, "extra": extra, "total": straight + credit + outside + extra, "steps": steps}


def case_due(case, rounded=False):
    """The whole case: {"total", "extra", "weeks"}. Each workweek stands alone (778.104)."""
    if not isinstance(case, dict) or not isinstance(case.get("weeks"), list) or not case["weeks"]:
        raise BadCase("a case needs a list of weeks")
    weeks, bonus = case["weeks"], case.get("bonus")
    shares = [F(0)] * len(weeks)
    if bonus:
        amount, spread = num(bonus.get("amount"), "bonus amount"), bonus.get("spread")
        hours = [num(w.get("hours"), "hours") for w in weeks]
        if spread == "weeks":
            shares = [amount / len(weeks)] * len(weeks)
        elif spread == "month":
            shares = [amount * PER_WEEK["month"]] * len(weeks)
        elif spread == "hours" and sum(hours):
            shares = [amount * h / sum(hours) for h in hours]
        else:
            raise BadCase("a longer bonus is spread by weeks, hours or month")
    out = [week_due(w, s, rounded) for w, s in zip(weeks, shares)]
    return {"total": sum(w["total"] for w in out), "extra": sum(w["extra"] for w in out), "weeks": out}
