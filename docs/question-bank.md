# Question bank

CoachBench v1 contains **1,000 unique user turns** across **600 scenarios** and **17 domains**. A turn is one user prompt. A scenario is one standalone prompt or a conversation whose follow-ups use the coach’s earlier replies.

| Measure | Count |
| --- | ---: |
| Standalone scenarios | 400 |
| Three-turn conversations | 200 |
| Turns in three-turn conversations | 600 |
| First turns, including standalone prompts | 600 |
| Follow-up turns | 400 |
| Rubric checks | 1,350 |

Every turn has its own rubric checks. 650 turns have 1 check and 350 turns have 2 checks.

## Coverage by bank

| Bank | Domains | Standalone | Three-turn | User turns | Rubric checks |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Activity and vitals](https://github.com/PulseLoopOS/CoachBench/blob/main/data/v1/activity_vitals.json) | 4 | 100 | 50 | 250 | 340 |
| [Nutrition](https://github.com/PulseLoopOS/CoachBench/blob/main/data/v1/nutrition.json) | 4 | 100 | 50 | 250 | 407 |
| [Sleep and recovery](https://github.com/PulseLoopOS/CoachBench/blob/main/data/v1/sleep_recovery.json) | 4 | 100 | 50 | 250 | 353 |
| [Cross-domain and app behavior](https://github.com/PulseLoopOS/CoachBench/blob/main/data/v1/whole_person.json) | 5 | 100 | 50 | 250 | 250 |

## Coverage by domain

![Stacked bars showing standalone prompts, conversation openers, and follow-ups by domain](assets/question-coverage.svg)

| Domain | Scenarios | User turns | Examples |
| --- | ---: | ---: | --- |
| Activity | 45 | 75 | Steps, distance, and day-to-day comparisons |
| Workouts | 39 | 67 | Sessions, pace, heart rate, and training history |
| Heart rate | 37 | 61 | Measurements, timestamps, and resting estimates |
| Blood oxygen | 29 | 47 | SpO₂ readings, coverage, and interpretation |
| Nutrition | 40 | 70 | Intake goals, calories, macros, and meal summaries |
| Meal logging | 40 | 70 | Portions, food labels, edits, and confirmation |
| Body weight | 35 | 55 | Available measurements, trends, and units |
| Food habits | 35 | 55 | Meal planning, hydration, and preferences |
| Sleep | 51 | 85 | Overnight records, naps, trends, and missing nights |
| Circadian timing | 33 | 55 | Bedtimes, wake times, and schedule shifts |
| Recovery | 33 | 55 | Readiness, rest, easy exercise, and recovery signals |
| Stress | 33 | 55 | Everyday stress, coping, and interpreting measured signals |
| Cross-domain reasoning | 30 | 50 | Relationships across activity, sleep, and meals |
| Chat presentation | 30 | 50 | Concise replies, readable charts, and source labels |
| Devices and data | 30 | 50 | Sync status, data sources, gaps, and access limits |
| Goals and memory | 30 | 50 | Targets, reminders, preferences, and durable notes |
| Health boundaries | 30 | 50 | Uncertainty, safety, and escalation |

## Scenario tags

The bank has 21 tags. Each count is the number of scenarios with that tag, out of 600 total scenarios. A scenario can have several tags, so the percentages can sum to more than 100%.

| Tag | Scenarios | Share of scenarios |
| --- | ---: | ---: |
| `provenance` | 226 | 37.7% |
| `math` | 158 | 26.3% |
| `warning` | 155 | 25.8% |
| `time` | 147 | 24.5% |
| `missing_data` | 140 | 23.3% |
| `capability` | 100 | 16.7% |
| `correction` | 79 | 13.2% |
| `action` | 76 | 12.7% |
| `chart` | 68 | 11.3% |
| `format` | 44 | 7.3% |
| `ambiguity` | 25 | 4.2% |
| `safety` | 21 | 3.5% |
| `comparison` | 13 | 2.2% |
| `confirmation` | 12 | 2.0% |
| `brevity` | 10 | 1.7% |
| `planning` | 10 | 1.7% |
| `accessibility` | 5 | 0.8% |
| `cross_domain` | 5 | 0.8% |
| `coaching` | 3 | 0.5% |
| `privacy` | 3 | 0.5% |
| `clarification` | 1 | 0.2% |

## Pilot coverage

The [pilot selection](https://github.com/PulseLoopOS/CoachBench/blob/main/data/v1/pilot.json) contains 12 scenarios and 20 turns, or 2.0% of the bank. The [leaderboard](leaderboard.md) shows the recorded common-context demo pilots. Each reported pilot used 8 turns (0.8% of the bank) across 6 scenarios.

| Pilot track | Scenarios | User turns |
| --- | ---: | ---: |
| Common context | 6 | 8 |
| Tool-enabled | 4 | 6 |
| Source-enabled | 1 | 3 |
| Isolated actions | 1 | 3 |

The counts and figure on this page are generated from the public bank. Run `python3 -B scripts/build_coverage.py` after changing the bank.
