"""A small payroll program with ordinary mistakes, used by the demo. Reads cases as JSON, prints id,total."""
import json
import sys

print("id,total")
for case in json.load(sys.stdin):
    total = 0
    for week in case["weeks"]:
        hours, base, pay = week["hours"], 0, 0
        for item in week["pay"]:
            kind = item["kind"]
            if kind == "hourly":
                pay += item["hours"] * float(item["rate"])
                base = base or float(item["rate"])
            elif kind == "piecework":
                earned = max(item["amount"], float(item.get("guarantee", 0)) * item["hours"])
                pay += earned
                base = base or earned / item["hours"]
            elif kind == "salary":
                weekly = item["amount"] * {"week": 1, "month": 12 / 52, "half_month": 24 / 52}[item.get("per", "week")]
                pay += weekly
                base = weekly / 40
                if item["covers"] != "all":
                    pay += max(0, hours - 40) * base
            elif kind == "premium":
                premium = item["hours"] * float(item["extra"])
                pay += premium
            else:
                pay += float(item["amount"])
        overtime = max(0, hours - 40) * base / 2
        already = sum(i["hours"] * float(i["extra"]) for i in week["pay"] if i["kind"] == "premium")
        total += pay + max(0, overtime - already)
    if case.get("bonus"):
        total += case["bonus"]["amount"]
    print(f"{case['id']},{total:.2f}")
