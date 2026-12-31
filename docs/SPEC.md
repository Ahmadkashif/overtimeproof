# Spec

**User:** someone who writes, sets up or audits payroll software for employees covered by US federal overtime law.

## Criteria

1. Gives the figures printed in 29 CFR part 778 for its worked examples, and says where it does not.
2. Handles hourly pay, two rates, piecework, salaries, bonuses for one or several weeks, premiums that count toward overtime, and pay that does not count.
3. Makes test cases that each aim at one rule.
4. Runs a payroll program on the cases, or reads its results, and shows where it pays too little, with the section and the arithmetic.
5. Never flags a program that follows the rule, with the regular rate exact or cut to cents.
6. Names a usual mistake only when it explains every short case of that kind.
7. `demo` works offline and writes one page with nothing loaded from elsewhere.

## Out of scope

- State and city law, union contracts, minimum wage, and who is exempt from overtime.
- What counts as hours worked, or whether a bonus really is a gift. You say what each payment is.
- Special arrangements: guaranteed weekly contracts (778.402 to 778.414), agreed piece rates or job rates for overtime hours (778.415 to 778.421), and daily limits under section 7(b) (778.602).
