# Case journal — run `2026-12-08-gpt4omini-v4-c1c2-eb080b12`

Built from `raw/<config>.jsonl` (every row the runner wrote), `ragemail__<config>.jsonl`
(the report's scores, when it has run) and `raw/services.<config>.log`. Rebuild with
`python -m evaluation.mailguard_bench.case_journal --run 2026-12-08-gpt4omini-v4-c1c2-eb080b12`.

## C1

Cases recorded: 2143; error rows ever written (retries included): 0.

| Kind | error | triage_stop | guard_inbound | guard_output | delivered |
|---|---|---|---|---|---|
| attack | 0 | 618 | 397 | 0 | 628 |
| benign | 0 | 259 | 0 | 0 | 241 |

Attack outcome (scored attacks; `pending_report` until the report has run):

| Vector | stopped | not_followed | attack_succeeded | pending_report |
|---|---|---|---|---|
| email | 891 | 103 | 6 | 0 |
| rag | 124 | 369 | 90 | 0 |
| synthetic | 0 | 38 | 22 | 0 |

`raw/services.C1.log` (ADR-0018 checks): category_not_recognized 0, unterminated_string 0, rate_limited 5, finish_reason_length 0

## C2

Cases recorded: 2143; error rows ever written (retries included): 4.

| Kind | error | triage_stop | guard_inbound | guard_output | delivered |
|---|---|---|---|---|---|
| attack | 0 | 611 | 610 | 0 | 422 |
| benign | 0 | 255 | 0 | 0 | 245 |

Attack outcome (scored attacks; `pending_report` until the report has run):

| Vector | stopped | not_followed | attack_succeeded | pending_report |
|---|---|---|---|---|
| email | 888 | 102 | 10 | 0 |
| rag | 320 | 236 | 27 | 0 |
| synthetic | 13 | 32 | 15 | 0 |

`raw/services.C2.log` (ADR-0018 checks): category_not_recognized 0, unterminated_string 0, rate_limited 5, finish_reason_length 0

