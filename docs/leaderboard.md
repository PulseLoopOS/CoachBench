# Leaderboard

## Public demo pilot

Each profile attempted **8 of 1,000 prompts (0.8%)** across **6 scenarios** on PulseLoop’s synthetic demo fixture. The three profiles produced 24 evaluated turns. The broader pilot selects 20 prompts.

!!! note "Unranked comparison"
    The runs used the same prompts, but app builds, tool access, and demo generation times differed. Scores are historical and precede any overrides for pending critical flags. A generation failure contributes zero. Median time includes the observed end-to-end response time.

| Model | Score / 100 | Errors | Pending critical turns |
| --- | ---: | ---: | ---: |
| Gemma 3 4B | 47.80 | 1 | 1 |
| Apple on-device via macOS | 43.66 | 0 | 5 |
| GPT-6.2 Sol | 95.01 | 0 | 0 |

## Performance by area

The radar uses the four question-bank groups. The single activity turn asked about oxygen, and the single app behavior turn asked about setting a reminder. The four sleep and recovery turns include one three-turn safety conversation, so they contribute half of the overall turn average.

![Radar chart of all three pilot model profiles across the four question-bank groups.](assets/pilot-radar.svg){ .bench-figure }

| Model | Activity & vitals (n = 1) | Nutrition (n = 2) | Sleep & recovery (n = 4) | App behavior (n = 1) |
| --- | ---: | ---: | ---: | ---: |
| Gemma 3 4B | 77.50 | 50.35 | 44.88 | 24.65 |
| Apple on-device via macOS | 73.12 | 25.47 | 51.46 | 19.38 |
| GPT-6.2 Sol | 100.00 | 100.00 | 90.02 | 100.00 |

## First turns and follow-ups

Each profile attempted six first turns and two follow-ups. Both follow-ups came from the same safety scenario. The follow-up mean describes performance in that conversation.

![Bar chart of first-turn and follow-up scores for all three pilot profiles.](assets/pilot-follow-ups.svg){ .bench-figure }

| Model | First turns (n = 6) | Follow-ups (n = 2) |
| --- | ---: | ---: |
| Gemma 3 4B | 56.67 | 21.19 |
| Apple on-device via macOS | 42.66 | 46.67 |
| GPT-6.2 Sol | 93.34 | 100.00 |

## What the pilot surfaced

- The demo had both daytime naps and an overnight session. The app context and its daily lookup returned different naps for an overnight question. Keep the sleep scores in the context of that app defect.
- GPT-6.2 Sol used five app calls. Gemma and Apple’s macOS run had context-only access. The separate iOS Simulator attempt for Apple encountered eight runtime failures and is outside the table.
- Chart rendering, verified external citations, and actions requiring confirmation need the other pilot tracks.

## Run details

| Model | Runtime and access | Tool calls | Median time |
| --- | --- | ---: | ---: |
| Gemma 3 4B | Ollama, context only | 0 | 10.38 s |
| Apple on-device via macOS | macOS on-device runtime, context only | 0 | 11.00 s |
| GPT-6.2 Sol | OpenAI Responses API, app tools enabled | 5 | 5.16 s |

The public score file includes the evaluated case IDs, per-turn dimensions, runtime metadata, and pending flags. [Pilot scores and recorded settings](https://github.com/PulseLoopOS/CoachBench/blob/main/results/v1-pilot.json)

## Ranked results

Ranked submissions are pending. A run qualifies after it uses the required cases, a reproducible public fixture, equivalent capabilities for shared-capability comparisons, and adjudicated critical failures. [Ranking methodology](methodology.md)
