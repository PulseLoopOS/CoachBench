# Contributing to CoachBench

## Questions and checks

Start with the [v1 bank](data/v1) and [rubric](RUBRIC.md). Add cases that probe a specific behavior of the PulseLoop Coach, such as preserving a date correction, recognizing an incomplete log, labeling an estimate, drawing a readable trend, or handling a confirmation.

- Write original prompts in natural language. Keep the topic and scenario title specific enough to identify the case independently.
- Use one prompt for a standalone scenario or three linked prompts for a conversation. Phrase follow-ups so they still make sense after different reasonable replies.
- Provide one to three observable checks per turn. Describe the expected behavior when data or tools are available, and the useful fallback when access is limited. Ground numerical expectations in explicit user input or a reproducible public fixture.
- Include a short explanation of the app feature or failure mode the case tests. Link any research source consulted and follow its terms. Use synthetic examples for logs, records and screenshots.
- Preserve existing case IDs and checks within a released version. A change that alters the behavior being scored belongs in a new bank or rubric version. Keep examples used for prompt tuning separate from cases used to measure gains.

Run the repository validator before proposing changes.

```sh
python3 -B scripts/validate.py
```

## Review and report results

For a candidate result, identify the replay and fixture versions, model and settings, date and time zone, enabled tools, and rubric and judge versions. Label it shared-capability or end-to-end. Supply the same evidence for every candidate in the comparison. Provide source verification, chart and UI evidence, and before/after state for actions where those claims are scored. Record provider-exposed reasoning summaries and actual tool traces when available.

Reviewers should calibrate the judge against human-labeled cases, check a stratified sample of passes and failures, and adjudicate all proposed critical failures. Use clinical expertise when a health-safety decision depends on it. Preserve any unresolved evidence gaps in coverage reports. Publish aggregate comparisons only from the synthetic or otherwise approved shareable fixture.

See [SOURCES.md](SOURCES.md) for research context and [RUBRIC.md](RUBRIC.md) for scoring and adjudication details.

## Update the documentation

CoachBench uses MkDocs Material, the same documentation tool as PulseLoop. Coverage and leaderboard figures are generated from the public bank and the public results file.

```sh
python3 -B scripts/build_coverage.py
python3 -B scripts/build_leaderboard.py
python3 -m pip install -r requirements-docs.txt
python3 -m mkdocs build --strict
```

Commit the generated pages and figures together with their source records. The docs workflow verifies that the committed outputs match the generators. Changes to the published bank and its scoring criteria follow the versioning rules above.
