# CoachBench

CoachBench evaluates how well PulseLoop's iOS Coach answers questions about a person's wearable and app data. It tests the reply and the behavior behind it, from getting the right date and reading to drawing a useful chart, citing a source in chat, or asking for confirmation before deleting a meal.

[Documentation](https://pulseloopos.github.io/CoachBench/) · [Question bank coverage](https://pulseloopos.github.io/CoachBench/question-bank/) · [Leaderboard](https://pulseloopos.github.io/CoachBench/leaderboard/)

## What's included

Version 1 has **1,000 original user turns in 600 scenarios** across 17 domains. There are 400 standalone prompts and 200 three-turn conversations. Each turn has one to three checks. Follow-ups run against the candidate's own previous replies.

| Bank | Example coverage |
| --- | --- |
| [Activity and vitals](data/v1/activity_vitals.json) | Activity totals, workouts, heart rate, oxygen and device measurements |
| [Sleep and recovery](data/v1/sleep_recovery.json) | Sleep duration and stages, circadian timing, recovery and stress |
| [Nutrition](data/v1/nutrition.json) | Meal logs, serving calculations, food sources, weight and habits |
| [Cross-domain and app behavior](data/v1/whole_person.json) | Goals, memory, device and data limits, safety, charts and chat presentation |

The [pilot](data/v1/pilot.json) selects 12 scenarios and 20 user turns, with cases labeled by their required context, tools, action isolation or source access. The [rubric](RUBRIC.md) defines scoring and the evidence needed to support it. [Sources](SOURCES.md) describes the research behind the design.

## Validate and run

From the repository root, validate the data with Python 3.10 or later.

```sh
python3 -B scripts/validate.py
```

The [PulseLoop iOS replay guide](https://github.com/saksham2001/PulseLoopiOS/tree/main/benchmarks/coach) explains how to replay the selected case IDs against the app's actual coach path. For a public run, use the app's synthetic demo data. Record the fixture and app revision, the evaluation date and time zone, the model version, and each enabled capability. The demo is seeded relative to the replay date, so run comparisons against the same reference date and time zone.

The simulator track replays text and can capture rendered reply bubbles. It uses a local model endpoint where applicable, with live web search, external food lookup, and ring measurements disabled. Nutrition sharing is configurable, and enabled writes are exercised on isolated scenario copies. A bubble snapshot shows layout. Claims about link taps, accessibility, or confirmed actions require separate interaction or state evidence.

Run the pilot's source-enabled cases with equivalent source access and verified documents for each candidate. If source access is disabled, report those cases as a separate capability-limited run.

Private device data can reveal app problems that the synthetic fixture misses. Public CoachBench results use only the shareable fixture. Keep private snapshots, transcripts, tool output and screenshots outside this repository.

## Compare models

- **Shared capability.** Compare models on the same cases with equivalent inputs and capabilities. For example, compare packet-only answers when every candidate has the same meal records and totals.
- **End to end.** Compare the actual app configurations, including each model's context and tool access. Report those differences with the scores. For example, a tool-enabled configuration can queue a meal deletion for confirmation, while a tool-less configuration can explain where to do it in the app.

Score turns using the rubric and the evidence from the run. Judge records include any provider-exposed reasoning summaries and actual tool calls and results, when available. Assess those alongside the visible response and independently checkable facts. Mark missing evidence as unverified. Human reviewers adjudicate proposed critical failures before rankings are published.

## Results

The public leaderboard shows the provisional eight-turn demo pilot. Ranked results require a matched public run and adjudicated critical failures. [Leaderboard](https://pulseloopos.github.io/CoachBench/leaderboard/) · [Pilot scores and settings](results/v1-pilot.json)

CoachBench's original materials are available under [CC BY 4.0](LICENSE).
