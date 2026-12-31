"""overtimeproof week | cases | check | run | law | demo"""
import argparse
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

from . import page
from .cases import make
from .check import judge, printed
from .law import EXAMPLES
from .rule import BadCase, case_due, money, num

EXAMPLE = Path(__file__).parent / "example"


def load(path):
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data if "weeks" in data else {"weeks": [data]}]
    if not isinstance(data, list) or not data:
        raise BadCase("the file has no cases")
    for i, c in enumerate(data, 1):
        if not isinstance(c, dict):
            raise BadCase(f"case {i} is not an object")
        c.setdefault("id", f"case-{i}")
        try:
            case_due(c)
        except BadCase as e:
            raise BadCase(f"{c['id']}: {e}") from None
    if len({c["id"] for c in data}) != len(data):
        raise BadCase("two cases have the same id")
    return data


def read_totals(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or not {"id", "total"} <= set(rows[0]):
        raise BadCase("the payroll results need a CSV with id and total")
    return {r["id"]: num((r["total"] or "").replace("$", "").replace(",", ""), f"total for {r['id']}") for r in rows if r["total"]}


def report(rows):
    owed = sum(r["owed"] for r in rows.values())
    for r in rows.values():
        n = len(r["short"])
        extra = "".join([f", {r['over']} above the minimum" if r["over"] else "", f", {r['none']} without an answer" if r["none"] else ""])
        print(f"{'PAYS TOO LITTLE' if n else 'no answer' if r['none'] == r['cases'] else 'ok':16}{r['what']} ({r['section']}): {n} of {r['cases']} short{extra}")
        if n:
            c, got, due = r["example"]
            print(f"{'':16}likely cause: {r['mistake'] or 'not one of the usual mistakes'}")
            print(f"{'':16}example {c['id']}: paid {money(got)}, owed {money(due)}")
            for w in case_due(c)["weeks"]:
                print("".join(f"{'':18}{s}\n" for s in w["steps"]), end="")
    print(f"\nShort by {money(owed)} over {sum(r['cases'] for r in rows.values())} test cases.")
    return 1 if any(r["short"] for r in rows.values()) else 3 if any(r["none"] for r in rows.values()) else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    p = argparse.ArgumentParser(prog="overtimeproof", description="Checks payroll arithmetic against US federal overtime law, 29 CFR part 778. Not legal advice.")
    sub = p.add_subparsers(dest="do", required=True)
    c = sub.add_parser("week", help="work out one week or case from a JSON file"); c.add_argument("file")
    c = sub.add_parser("cases", help="print test cases as JSON"); c.add_argument("--count", type=int, default=280); c.add_argument("--seed", type=int, default=1)
    c = sub.add_parser("check", help="check a CSV of id,total against a case file"); c.add_argument("cases"); c.add_argument("totals")
    c = sub.add_parser("run", help="feed test cases to a program and check what it prints")
    c.add_argument("--count", type=int, default=280); c.add_argument("--seed", type=int, default=1); c.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("law", help="compare with the figures printed in the rule itself")
    c = sub.add_parser("demo", help="check the example payroll program and write demo/index.html"); c.add_argument("--out", default="demo/index.html")
    a = p.parse_args(argv)
    try:
        if a.do == "week":
            for case in load(a.file):
                d = case_due(case)
                for w in d["weeks"]:
                    print("\n".join(w["steps"]))
                print(f"overtime still owed {money(d['extra'])}, total due {money(d['total'])}")
            return 0
        if a.do == "law":
            wrong = 0
            for e in EXAMPLES:
                want, got = printed(e)
                wrong += want != got
                print(f"{'ok' if want == got else 'DIFFERS':8}{e[0]:15} {e[1]}: {e[3]} {money(want)}" + ("" if want == got else f", this tool gives {money(got)}"))
            print(f"\n{len(EXAMPLES) - wrong} of {len(EXAMPLES)} figures match")
            return 0
        if a.do == "check":
            return report(judge(load(a.cases), read_totals(Path(a.totals).read_text(encoding="utf-8-sig"))))
        if a.do in ("cases", "run") and not 1 <= a.count <= 100000:
            raise BadCase("count must be from 1 to 100000")
        if a.do == "cases":
            print(json.dumps(make(a.count, a.seed), indent=1))
            return 0
        if a.do == "run":
            command = a.command[1:] if a.command[:1] == ["--"] else a.command
            if not command:
                raise BadCase("give the command to run, such as: overtimeproof run -- python payroll.py")
            cases = make(a.count, a.seed)
        else:
            command, cases = [sys.executable, str(EXAMPLE / "payroll.py")], make(280)
        r = subprocess.run(command, input=json.dumps(cases), capture_output=True, text=True, timeout=300)
        if r.returncode:
            raise BadCase(f"the payroll program stopped with code {r.returncode}: {r.stderr.strip()[-300:]}")
        rows = judge(cases, read_totals(r.stdout))
        code = report(rows)
        if a.do == "demo":
            page.write(Path(a.out), rows, [(e, *printed(e)) for e in EXAMPLES])
            print(f"Wrote {a.out}")
            return 0
        return code
    except (BadCase, OSError, json.JSONDecodeError, UnicodeDecodeError, subprocess.TimeoutExpired) as e:
        print(e, file=sys.stderr)
        return 2
