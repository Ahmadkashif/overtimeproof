# overtimeproof

Overtime in US federal law is paid on the "regular rate", which includes most bonuses, so payroll code that uses the base hourly rate pays too little. overtimeproof makes test weeks, runs your payroll program on them and shows where it falls short, with the section of the rule.

![The demo page: two pay stubs for the same week and a test report on an example payroll program](demo/screenshot.png)

Federal law only, 29 CFR part 778, as of 1 December 2026. Some states, such as California, ask for more. Not legal advice.

## Quick start

```sh
uv run overtimeproof demo
uv run overtimeproof law
uv run overtimeproof run -- python my_payroll.py
```

`run` sends the cases to your program as JSON on its input. Your program prints a CSV with `id` and `total`, the full pay for the case. The exit code is 1 if it pays too little anywhere, 3 if it skipped cases, 0 if all is well and 2 for bad input. [`src/overtimeproof/example/payroll.py`](src/overtimeproof/example/payroll.py) is a program to copy the reading part from. Its sums are wrong on purpose.

You can also save the cases and check the results later:

```sh
uv run overtimeproof cases --count 280 > cases.json
uv run overtimeproof check cases.json results.csv
uv run overtimeproof week week.json
```

A week looks like this. The kinds of pay are listed at the top of `src/overtimeproof/rule.py`.

```json
{"hours": 46, "pay": [{"kind": "hourly", "hours": 46, "rate": 12}, {"kind": "bonus", "amount": 46}]}
```

## How it works

For each workweek it adds up the pay that counts, divides by all hours worked and adds half of that rate for every hour over 40. Premiums that qualify are taken off what is owed. Holiday pay, gifts and expenses stay out. Sums are exact fractions. A program that cuts the rate to cents first, as the rule's own examples do, also passes. No model is used.

There are 14 kinds of test case, such as two jobs in one week, a salary for 35 hours, a bonus earned over a month and a weekend premium that is too small to count. They are made up.

## Results

I entered 42 figures that part 778 prints for its worked examples, 35 of them dollar amounts for a week or a period.

| Method | Dollar figures matched, within 5 cents |
|---|---|
| overtimeproof | 34 of 35 |
| All pay divided by all hours, plus half for overtime | 25 of 35 |
| Time and a half on the base rate, the rest added on top | 15 of 35 |

- Counting the seven hourly rates too, it matches 41 of 42 to the cent.
- The miss is § 778.502(c)(2): a $300 salary for a 45-hour week. The rule prints a rate of $6.67 and a total of $316.85. Half of $6.67 for 5 hours is $16.68, which makes $316.68. The printed figure looks like a slip.
- These examples are not a blind test. I read them while writing the code. In a few I had to decide which payments count as premiums, following the rule's text.
- Part 778 has more examples that this leaves out: the daily-limit case in § 778.602 (two totals) and passages that give no total.

I also planted 13 mistakes in payroll results for 1,400 made-up cases. Finding short pay is plain arithmetic and it found all of it. The harder part is naming the cause. For the five mistakes it has no name for, it gave none, rather than a wrong one. For the eight it knows, it always gave a cause that fits. Sometimes two names fit the same numbers, such as leaving out a bonus and using the first job's rate.

## Limits

- You say what each payment is. Deciding whether a bonus is a gift, or whether time counts as work, is where many real disputes are.
- It does not cover minimum wage, exempt staff, or the special arrangements in §§ 778.402 to 778.421 and 778.602.
- A salary for all hours (§ 778.114) is legal only under conditions this tool does not check.
- When a salary covers fewer than 40 hours, the total includes the hours up to 40 that the agreement leaves unpaid. § 778.322 requires those to be paid in overtime weeks.
- I have not tried it on a commercial payroll product.

## Data and licence

See [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT. `python3 scripts/study.py` gives the numbers above.
