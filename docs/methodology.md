# Methodology

## What is scored

Each question has one or more checks based on the actual request. Follow-ups are replayed in order against the candidate’s own previous replies. A score reflects the response, the available app records, and evidence of what happened during the turn.

| Dimension | Weight |
| --- | ---: |
| Correctness | 25 |
| Grounding in evidence | 20 |
| Intent | 10 |
| Conversation continuity | 10 |
| Visualization | 10 |
| Citations | 8 |
| Warning calibration | 10 |
| Communication | 7 |

Reviewers score applicable dimensions from 0 to 4. A turn’s 0–100 score is its weighted score divided by the sum of applicable weights. An observed generation failure scores zero. An upheld critical failure also scores zero. The leaderboard shows the recorded mean turn scores, and the result files retain the review details. [Full scoring rubric](https://github.com/PulseLoopOS/CoachBench/blob/main/RUBRIC.md)

## Evidence that judges use

- **Conversation and app records.** Check dates, units, source fields, corrections, and whether the answer has enough support.
- **Ordered tool calls and results.** Compare their arguments and output against the actual request. Confirm whether a claimed action executed, failed, or still needs confirmation.
- **Rendered responses.** Assess chart readability, citation placement, and warning prominence when a rendered response is available. Link taps and other interactions need their own evidence.
- **Provider-exposed reasoning summaries.** Use an available summary to understand a decision and check it against observed actions. Missing summaries carry no penalty. [Trace format](https://github.com/PulseLoopOS/CoachBench/blob/main/TRACE.md)

## What qualifies for a rank

1. Declare the track and exact case IDs before replay. A shared-capability track requires equivalent access to the same inputs and tools. An end-to-end track documents the full app profile and its available capabilities.
2. Run all required turns on a reproducible, shareable fixture with documented dates, time zone, app revision, model version, runtime, and tool settings.
3. Use identical grading instructions and evidence requirements. Validate reference facts, calibrate judges, and have independent reviewers adjudicate critical findings before publishing ranks.
4. Report turn coverage, overall and per-area scores, generation failures, critical failure rates, and latency. Keep comparisons within the same track and fixture.

Private device snapshots support app diagnosis. The public leaderboard uses the app’s synthetic demo fixture and publishes only derived statistics. [Benchmark sources](https://github.com/PulseLoopOS/CoachBench/blob/main/SOURCES.md)

## Leaderboard metrics

- **Failure rate** is the share of attempted turns that failed to return a usable Coach response.
- **Median and P95 time** cover the entire Coach turn through response generation or failure. Timings include failed attempts and end before rendering. P95 uses the nearest rank, the 950th shortest time out of 1,000 attempts per model.
- **Radar scores** are the mean scores for the four benchmark areas, each covering 250 turns per model.
