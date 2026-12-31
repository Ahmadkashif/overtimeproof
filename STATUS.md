# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `77 passed in 4.30s`

**Demo:** `uv run overtimeproof demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. The rule's own figures | `test_figures_printed_in_the_rule`, `overtimeproof law`: 41 of 42 |
| 2. Kinds of pay | `test_each_week_stands_alone`, `test_premium_only_counts_when_it_qualifies`, `test_money_not_for_hours_never_pays_for_overtime`, `test_a_large_premium_leaves_nothing_owed_but_is_not_taken_back`, `test_no_overtime_at_or_under_40_hours`, `test_bad_cases_are_refused` |
| 3. Cases for each rule | `test_cases_are_repeatable_and_cover_every_kind` |
| 4. Runs or reads a payroll program | `test_run_and_check`, `test_week_command_shows_the_steps` |
| 5. No false flags | `test_a_right_program_is_never_flagged` |
| 6. Names mistakes with care | `test_usual_mistakes_are_named`, `test_an_unknown_mistake_is_found_but_not_given_a_name` |
| 7. Offline page | `test_demo_page_is_self_contained_and_escaped`, page viewed at 1100 and 375 pixels wide |

**Known gaps**

- Not tried on a real payroll product.
- The rule's examples were read while writing the code, so they are not a blind test.
- Federal law only, without the special arrangements listed in the spec.
