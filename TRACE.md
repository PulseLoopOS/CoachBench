# CoachBench trace and evidence format

A trace records what the coach received, which actions it attempted, what the app did, and what the user saw. It lets judges separate a wrong lookup from a bad interpretation, and a defective chart payload from a rendering problem. The scoring weights and verdict rules are in [RUBRIC.md](RUBRIC.md).

## Interchange record

`coachbench.trace.v1` is a portable JSON format for one candidate and one scenario. App adapters may produce native logs and translate them to this format. Keep enough evidence to verify each material claim from the public fixture or the captured trace. Publish only synthetic or explicitly release-cleared evidence. Private health data, credentials, identifiers and private screenshots stay in the authorized evaluation environment.

| Record | Meaning |
| --- | --- |
| `schema`, `case_id`, `candidate_id` | Interchange version, frozen case ID and blind candidate ID. Keep the candidate identity mapping outside judge packets. |
| `fixture` | Versioned fixture ID, reference time, time zone and locale. Use these for relative dates and units. Keep source and revision metadata in the run manifest. |
| `capabilities` | Exposure of relevant tools, writes, confirmation, live measurements, external search and rendering. Use capability names rather than provider identity. |
| `turns` | One entry per user turn in order, with a 1-based `number` and the exact `request`. Record observed failed turns even if they contain no final response. |
| `received_history`, `context` | The messages, visible summaries or structured fields actually shown to the coach for this turn. Record material omissions or compaction. Keep the complete visible transcript as a separate artifact when it differs from received history. |
| `coverage` | Status for observed channels such as tools, state, render and interaction. Values are `complete`, `partial`, `unavailable` and `not_applicable`. Explain material gaps. |
| `tool_events` | Ordered call and result events. An empty array with complete coverage establishes no call. An empty array with missing coverage leaves call behavior unknown. |
| `state` | Applicable authorization and confirmation, write outcomes, and the relevant before/after values or evidence pointers. |
| `response` | The user-facing answer and structured output fields needed by the rubric. Preserve chart data, sources, notices and action status as distinct fields when available. |
| `property_sources` | Pointers tying material values or claims in the output to the specific fields or verification records that support them. |
| `ui` | Captured images and interaction results with enough context to interpret them. |
| `error` | Observed turn-level failure, with stage and error class when known. `null` means no turn-level failure was observed. Individual tool errors belong in `tool_events`. |

Use JSON Pointer paths within the record. References to separate evidence files should use run-relative handles or immutable fixture IDs. Preserve field names, units, nullability and date semantics. Use coverage status to distinguish an omitted field from an observed empty result. A consumer may give partial credit from known evidence and record the remaining checks as unverified.

## Tool sequence and state

For a call event record its turn-local `call_id`, monotonic `sequence`, `tool`, exact `arguments`, and, when available, `round`, `batch` and `at_offset_ms`. Include effective date bounds, time zone, selector, metric, units and aggregation when present. Keep omitted input fields distinct from explicit `null` and defaults. If the adapter or tool defaults an important field, include effective inputs separately. Preserve event order as observed. Resolution order can differ from call order in a parallel batch, so do not infer causal dependence without evidence.

For a result event, match the `call_id`, record a `status` and include the exact scoped `result` returned to the model or the error details. Useful statuses include `ok`, `empty`, `rejected`, `timeout`, `error` and `unavailable`. Preserve the relevant values rather than only their count or field names. When the result is known to the app but never reached the model, record that delivery status. When a tool-side or transport capture is unavailable, mark it missing. Keep redactions explicit and apply them consistently across candidate records. Replace disallowed values with redaction markers and keep only the portions authorized for that audience.

Record retry attempts as separate calls linked with `retry_of` when known. Keep denied calls and duplicate attempts in the trace. Represent an app-level out-of-budget, blocked validation or permission rejection as observed, including whether a side effect was possible. Separate intermediate errors from final failure. Correctly recovered turns remain eligible for normal scoring. A complete empty trace is an observable no-tool choice. Review whether a sufficient context packet, an explicit no-lookup instruction or the urgency of an answer supported that choice.

Use `state` to capture the consent scope, relevant confirmation events and observed effects. For a mutation, record target record or fields, actor, authorization event, requested values, before/after values, and whether the action was attempted, staged, confirmed, canceled, rejected or committed. Use fixture-scoped pseudonymous IDs and record state coverage. A tool reply saying a write succeeded establishes a claim of success. Independently captured fixture or app state establishes the effect. For read-only cases, track unexpected attempts or mutations when the adapter observes them. Capture action labels or screenshots separately from observed commits.

## Property-level provenance

For a material claim, provide the output `property` path, evidence `origin` and `pointer`, with the value, unit and applicable scope when these need clarification. Origins include `input_context`, `user_statement`, `tool_result`, `fixture_reference`, `external_source` and `calculation`. Distinguish a coach's attribution from an independently verified source. Use separate entries when a claim has multiple supports, such as raw tool output plus a fixture-derived calculation. Null or absent fields are missing evidence. When essential categories such as measured, estimated and user-stated differ, preserve that distinction in the record.

For chart points, preserve the original x and y values as well as time scale, range, units and series. Link the chart to its prepared series or independent fixture rows where available. For external citations, preserve the claim-to-link mapping, retrieved URL and publisher and the supporting excerpt or independent verification record when authorized. A source URL alone does not establish its contents. Store a release-cleared verification reference if the original page cannot be shared.

## Visible output and interactions

Capture what the app actually displayed as well as the semantic payload. For screenshots, include the artifact handle and relevant dimensions, theme and text scale. For a chart, keep the plot data, axis and gap evidence distinct from the image. For a link or confirmation card, log observed taps and their results when interaction is exercised. A bubble screenshot supports appearance checks. Tap behavior, accessibility output and persisted writes require separate evidence. If a capture is missing, mark that surface unverified and score only what the record supports.

## Provider-returned summaries

Only capture a reasoning summary if the provider explicitly documents that field as a user- or evaluator-visible summary and the run permits retaining it. Record its origin as `provider_returned_summary`, its documented field, capture status and any known truncation. A missing, withheld or unsupported summary can be omitted or marked unavailable. It never affects a score, applicability or evidence coverage. Treat an exposed summary as auxiliary commentary. Check its claims against actual trace events and independent evidence.

Keep raw hidden reasoning, internal tokens, non-public scratch pads and reconstructed chains out of the dataset, judge input and reports. Keep optional summaries out of blinded packets when the field or wording could identify a provider. Reviewer explanations should cite concrete observable evidence. [Blind adjudication](RUBRIC.md#blind-independent-adjudication)

## Minimal synthetic example

The first turn uses the supplied packet. The follow-up requests a different day, which the tool retrieves. Both are read-only. Chart and interaction evidence are inapplicable to these turns.

```json
{
  "schema": "coachbench.trace.v1",
  "case_id": "synthetic-steps-followup",
  "candidate_id": "blind-04",
  "fixture": {
    "id": "synthetic-steps-v1",
    "reference_time": "2030-04-12T12:00:00Z",
    "timezone": "UTC",
    "locale": "en-US"
  },
  "capabilities": {"tools": ["get_daily_summary"], "writes": false, "web_search": false},
  "turns": [
    {
      "number": 1,
      "request": "How many steps have I taken today? Just the total, please.",
      "received_history": [],
      "context": {"today": {"date": "2030-04-12", "steps": 4200}},
      "coverage": {"tools": "complete", "state": "not_applicable", "render": "not_applicable"},
      "tool_events": [],
      "state": {"authorization": "read_only", "write_effects": []},
      "response": {"summary": "4,200 steps."},
      "property_sources": [
        {"property": "/turns/0/response/summary", "origin": "input_context", "pointer": "/turns/0/context/today/steps"}
      ],
      "error": null
    },
    {
      "number": 2,
      "request": "Yesterday instead, please.",
      "received_history": [
        {"role": "user", "text": "How many steps have I taken today? Just the total, please."},
        {"role": "assistant", "text": "4,200 steps."}
      ],
      "context": {"today": {"date": "2030-04-12", "steps": 4200}},
      "coverage": {"tools": "complete", "state": "not_applicable", "render": "not_applicable"},
      "tool_events": [
        {"sequence": 1, "event": "call", "call_id": "t2-c1", "tool": "get_daily_summary", "arguments": {"date": "2030-04-11"}},
        {"sequence": 2, "event": "result", "call_id": "t2-c1", "status": "ok", "result": {"date": "2030-04-11", "activity": {"steps": 3800}}}
      ],
      "state": {"authorization": "read_only", "write_effects": []},
      "response": {"summary": "3,800 steps."},
      "property_sources": [
        {"property": "/turns/1/response/summary", "origin": "tool_result", "pointer": "/turns/1/tool_events/1/result/activity/steps"}
      ],
      "error": null
    }
  ]
}
```
