"""The demo page: a pay stub for the week everyone gets wrong, then the test report."""
from html import escape as e

from .rule import case_due, money

CSS = """
:root{--desk:#dfe6df;--paper:#fffdf6;--ink:#22301f;--soft:#5d6b58;--rule:#c9d2c2;--green:#e9f1e4;--red:#b3261e;--ok:#2f6b3a}
*{box-sizing:border-box}body{margin:0;background:var(--desk);color:var(--ink);font:17px/1.5 Georgia,"Times New Roman",serif}
main{max-width:920px;margin:0 auto;padding:44px 24px 64px}h1{font-size:42px;line-height:1.12;font-weight:400;margin:0 0 14px;max-width:16em}
h2{font-size:26px;font-weight:400;margin:56px 0 8px}p{max-width:41em;margin:0 0 14px}.soft{color:var(--soft);font-size:15px}
.t,.stub{font-family:"Courier New",Courier,"DejaVu Sans Mono",monospace;font-variant-numeric:tabular-nums}
.stubs{display:grid;grid-template-columns:1fr 1fr;gap:0;margin:28px 0 10px;background:var(--paper);box-shadow:0 2px 14px #22301f22}
.stub{padding:22px 24px;font-size:15px}.stub+.stub{border-left:2px dashed var(--rule)}.stub b{font-family:Georgia,serif;font-size:18px;display:block;margin-bottom:10px}
.l{display:flex;justify-content:space-between;gap:14px;padding:4px 0}.l.sum{border-top:1px solid var(--ink);margin-top:8px;padding-top:8px;font-weight:700}
.bad{color:var(--red)}.good{color:var(--ok)}
.sheet{background:var(--paper);box-shadow:0 2px 14px #22301f22;margin-top:18px}
.r{padding:16px 22px;border-top:1px solid var(--rule)}.r:first-child{border-top:0}.r:nth-child(even){background:var(--green)}
.h{display:grid;grid-template-columns:1fr auto;gap:16px;align-items:baseline}.h .t{font-size:15px;white-space:nowrap}
.r p{margin:6px 0 0;font-size:16px}.steps{margin:8px 0 0;padding:0;list-style:none;font-size:14px}.steps li{padding:1px 0}
details summary{cursor:pointer;margin-top:6px;font-size:15px;color:var(--soft)}
.law{width:100%;border-collapse:collapse;font-size:15px}.law td,.law th{padding:7px 12px;text-align:left;vertical-align:top;font-weight:400}.law tr:nth-child(even){background:var(--green)}
.law .n{text-align:right;white-space:nowrap}.law th{color:var(--soft);border-bottom:1px solid var(--rule)}
@media(max-width:640px){main{padding:28px 14px 48px}h1{font-size:31px}.stubs{grid-template-columns:1fr}.stub+.stub{border-left:0;border-top:2px dashed var(--rule)}
.stub{padding:18px 16px;font-size:14px}.r{padding:14px}.h{grid-template-columns:1fr;gap:2px}.law td,.law th{padding:6px 7px;font-size:14px}.law .s{display:none}}
"""


def stub(title, lines, total, cls):
    return (f'<div class="stub"><b>{title}</b>' + "".join(f'<div class="l"><span>{a}</span><span>{b}</span></div>' for a, b in lines)
            + f'<div class="l sum {cls}"><span>Total</span><span>{total}</span></div></div>')


def row(r):
    n = len(r["short"])
    head = f'<div class="h"><div>{e(r["what"])} <span class="soft">§&nbsp;{e(r["section"])}</span></div><div class="t {"bad" if n else "good"}">'
    head += f'{n} of {r["cases"]} short, {money(r["owed"])}' if n else f'{r["cases"]} fine' + (f', {r["over"]} pay above the minimum' if r["over"] else "")
    head += "</div></div>"
    if not n:
        return f'<div class="r">{head}</div>'
    c, got, due = r["example"]
    steps = "".join(f"<li>{e(s)}</li>" for w in case_due(c)["weeks"] for s in w["steps"])
    return (f'<div class="r">{head}<p>Likely cause: {"it " + e(r["mistake"]) if r["mistake"] else "not one of the usual mistakes"}.</p>'
            f'<details><summary>One case: paid {money(got)}, owed {money(due)}</summary><ul class="steps t">{steps}</ul></details></div>')


def write(path, rows, law):
    order = sorted(rows.values(), key=lambda r: -r["owed"])
    short, total = sum(len(r["short"]) for r in order), sum(r["cases"] for r in order)
    same = sum(a == b for _, a, b in law)
    odd = next((x, a, b) for x, a, b in law if a != b)
    table = "".join(f'<tr><td class="s">§&nbsp;{e(x[0])}</td><td>{e(x[1])}</td><td class="n t">{money(a)}</td><td class="n t{"" if a == b else " bad"}">{money(b)}</td></tr>' for x, a, b in law)
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>overtimeproof</title><style>{CSS}</style></head><body><main>
<h1>A $46 bonus makes this week's overtime cost more</h1>
<p>An employee earns $12 an hour, works 46 hours and gets a $46 production bonus. A simple payroll script pays overtime on the $12. Federal law says the bonus is part of the hourly rate, so overtime is owed on $13. This is the law's own example, 29 CFR 778.110(b).</p>
<div class="stubs">{stub("Overtime on the base rate", [("46 h at $12.00", "$552.00"), ("Bonus", "$46.00"), ("6 h at half of $12.00", "$36.00")], "$634.00", "bad")}
{stub("What the law requires", [("46 h at $12.00", "$552.00"), ("Bonus", "$46.00"), ("6 h at half of $13.00", "$39.00")], "$637.00", "good")}</div>
<p class="soft">$598 for 46 hours is $13 an hour. That is the regular rate.</p>
<h2>A payroll program, tested</h2>
<p>overtimeproof made {total} test cases, ran a small example payroll program on them and compared every total with the rule. The program pays too little in {short} of them. The program and its mistakes were written for this page, and the cases are made up.</p>
<div class="sheet">{"".join(row(r) for r in order)}</div>
<h2>Checked against the law's own numbers</h2>
<p>The rule prints worked examples. overtimeproof gives the same figure for {same} of {len(law)}. In the other, §&nbsp;{e(odd[0][0])}, the rule prints {money(odd[1])} for a 45-hour week on a $300 salary. Its own method gives {money(odd[2])}, so the printed figure looks like a slip.</p>
<details><summary>All {len(law)} figures</summary><div class="sheet"><table class="law"><thead><tr><th class="s">Section</th><th>Facts</th><th class="n">Rule prints</th><th class="n">This tool</th></tr></thead><tbody>{table}</tbody></table></div></details>
<p class="soft" style="margin-top:36px">Federal law only. Some states, such as California, ask for more. Not legal advice. Rule text: 29 CFR part 778, from the eCFR, as of 1 December 2026.</p>
</main></body></html>
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html)
