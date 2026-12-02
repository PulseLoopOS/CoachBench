"""Validate the public pilot and generate its MkDocs page and figures."""

import argparse
from collections import Counter, defaultdict
from html import escape
from math import isclose
from pathlib import Path
from statistics import mean

from validate import BANKS, DATA, read_json, require, validate_bank, validate_pilot


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/v1-pilot.json"
GROUPS = {
    "activity_vitals": "Activity & vitals",
    "nutrition": "Nutrition",
    "sleep_recovery": "Sleep & recovery",
    "whole_person": "App behavior",
}
STYLES = {
    "gpt-6.2-sol": ("#b4a1ff", "", "circle"),
    "gemma3-4b": ("#4edbd0", "10 5", "square"),
    "apple-on-device-macos": ("#ffc276", "3 5", "diamond"),
}
FIGURE_CSS = """
text { font-family: Inter, system-ui, sans-serif; fill: #edf0ff }
.muted { fill: #aab5d1 }
.label { font-size: 17px; font-weight: 650 }
.detail { font-size: 14px }
.value { font-size: 15px; font-weight: 650; font-variant-numeric: tabular-nums }
.grid { stroke: #354059; fill: none }
"""


def validate_results(data):
    prompts = {}
    bank = {
        name: validate_bank(name, read_json(DATA / f"{name}.json"), prompts)
        for name in BANKS
    }
    pilot = read_json(DATA / "pilot.json")
    _, tracks = validate_pilot(pilot, bank)
    cohort = data["cohort"]
    require(data["bank_version"] == pilot["bank_version"], "pilot result bank version mismatch")
    require(data["ranking_eligible"] is False, "this report is for an unranked pilot")
    require(cohort["full_bank_turns"] == len(prompts), "full bank turn count mismatch")
    require(cohort["selected_pilot_turns"] == sum(tracks.values()), "selected pilot turn count mismatch")

    entries = [
        (group["bank"], case["id"])
        for group in pilot["groups"]
        for case in group["cases"]
        if case["track"] == cohort["pilot_track"]
    ]
    case_lookup = {case["case_id"]: case for case in cohort["cases"]}
    require(set(case_lookup) == {case_id for _, case_id in entries}, "cohort cases do not match the pilot track")
    expected_turns = set()
    for bank_name, case_id in entries:
        record = bank[bank_name][case_id]
        expected = case_lookup[case_id]
        require(expected["bank"] == bank_name and expected["domain"] == record["domain"],
                f"{case_id}: wrong bank or domain")
        require(expected["turn_count"] == len(record["turns"]), f"{case_id}: wrong turn count")
        expected_turns.update((case_id, index) for index in range(1, len(record["turns"]) + 1))
    require(len(expected_turns) == cohort["turn_count"], "cohort turn count mismatch")

    weights = data["scoring"]["dimension_weights"]
    require(sum(weights.values()) == 100 and all(w > 0 for w in weights.values()), "invalid rubric weights")
    profiles = data["profiles"]
    require(len(profiles) == len(STYLES) and {p["id"] for p in profiles} == set(STYLES), "unexpected pilot profiles")
    for profile in profiles:
        rows = profile["turns"]
        counts = Counter((row["case_id"], row["turn"]) for row in rows)
        require(counts == Counter(expected_turns), f"{profile['id']}: missing or repeated turn")
        for row in rows:
            require(isclose(row["score"], calculate_score(row, weights), abs_tol=1e-9),
                    f"{profile['id']}: rubric score mismatch on {row['case_id']}/{row['turn']}")
        require(isclose(profile["overall_score"], mean(row["score"] for row in rows)), "mean score mismatch")
        for field, actual in (
            ("runtime_errors", sum(row["runtime_error"] for row in rows)),
            ("critical_turns_pending", sum(bool(row["critical_flags_pending"]) for row in rows)),
            ("tool_calls", sum(row["tool_calls"] for row in rows)),
        ):
            require(profile[field] == actual, f"{profile['id']}: wrong {field}")


def calculate_score(row, weights):
    if row["runtime_error"]:
        return 0.0
    dimensions = row["dimensions"]
    require(set(dimensions) == set(weights), "unexpected rubric dimensions")
    applicable = {key: rating for key, rating in dimensions.items() if rating is not None}
    require(applicable and all(type(rating) is int and 0 <= rating <= 4 for rating in applicable.values()),
            "invalid dimension rating")
    earned = sum(weights[key] * rating / 4 for key, rating in applicable.items())
    return 100 * earned / sum(weights[key] for key in applicable)


def bank_scores(data):
    cases = {case["case_id"]: case["bank"] for case in data["cohort"]["cases"]}
    scores = {}
    for profile in data["profiles"]:
        groups = defaultdict(list)
        for row in profile["turns"]:
            groups[cases[row["case_id"]]].append(row["score"])
        scores[profile["id"]] = {bank: mean(groups[bank]) for bank in GROUPS}
    return scores


def position_scores(profile):
    return tuple(
        mean(row["score"] for row in profile["turns"] if (row["turn"] == 1) == first)
        for first in (True, False)
    )


def svg(width, height, title, description, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title detail">
<title id="title">{escape(title)}</title>
<desc id="detail">{escape(description)}</desc>
<style>{FIGURE_CSS}</style>
<rect width="{width}" height="{height}" rx="18" fill="#101522"/>
{chr(10).join(content)}
</svg>
'''


def label(x, y, value, style="label", anchor="start"):
    return f'<text x="{x}" y="{y}" class="{style}" text-anchor="{anchor}">{escape(str(value))}</text>'


def symbol(x, y, style, radius=4.5):
    color, _, shape = style
    if shape == "circle":
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{color}"/>'
    offsets = (
        [(-radius, -radius), (radius, -radius), (radius, radius), (-radius, radius)]
        if shape == "square" else [(0, -radius), (radius, 0), (0, radius), (-radius, 0)]
    )
    return f'<polygon points="{point_string([(x + dx, y + dy) for dx, dy in offsets])}" fill="{color}"/>'


def point_string(points):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def radar(data):
    profiles = data["profiles"]
    scores = bank_scores(data)
    counts = Counter()
    for case in data["cohort"]["cases"]:
        counts[case["bank"]] += case["turn_count"]
    directions = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    center_x, center_y, radius = 290, 226, 125

    def point(direction, value):
        x, y = direction
        return center_x + x * radius * value / 100, center_y + y * radius * value / 100

    content = []
    for value in (25, 50, 75, 100):
        content.append(f'<polygon points="{point_string([point(d, value) for d in directions])}" class="grid"/>')
    for direction in directions:
        x, y = point(direction, 100)
        content.append(f'<line x1="{center_x}" y1="{center_y}" x2="{x}" y2="{y}" class="grid"/>')
    positions = [(290, 60, "middle"), (434, 219, "start"), (290, 384, "middle"), (146, 219, "end")]
    for bank, (x, y, anchor) in zip(GROUPS, positions):
        content.append(label(x, y, GROUPS[bank], anchor=anchor))
        content.append(label(x, y + 20, f"n = {counts[bank]}", "detail muted", anchor))
    for profile in profiles:
        profile_id = profile["id"]
        style = STYLES[profile_id]
        color, dash, _ = style
        points = [point(direction, scores[profile_id][bank]) for direction, bank in zip(directions, GROUPS)]
        content.append(
            f'<polygon points="{point_string(points)}" fill="{color}" fill-opacity="0.055" '
            f'stroke="{color}" stroke-width="2.5" stroke-dasharray="{dash or "none"}"/>'
        )
        content.extend(symbol(x, y, style) for x, y in points)
    content.append(label(290, 421, "Score 0–100 · rings every 25 points", "detail muted", "middle"))
    for index, profile in enumerate(profiles):
        y = 445 + index * 24
        style = STYLES[profile["id"]]
        color, dash, _ = style
        content.append(f'<line x1="154" x2="187" y1="{y}" y2="{y}" stroke="{color}" stroke-width="2.5" '
                       f'stroke-dasharray="{dash or "none"}"/>')
        content.append(symbol(170, y, style))
        content.append(label(198, y + 5, profile["label"], "detail"))
    return svg(580, 515, "Pilot scores by benchmark area",
               "A radar chart compares the historical pilot scores across four areas. "
               "Each axis shows its sample size. Exact values are in the table below.", content)


def follow_up_chart(data):
    color_by_stage = ("#b4a1ff", "#4edbd0")
    content = []
    x, width = 36, 480
    for index, profile in enumerate(data["profiles"]):
        y = 38 + index * 88
        content.append(label(x, y, profile["label"]))
        for row, (score, color) in enumerate(zip(position_scores(profile), color_by_stage)):
            top = y + 12 + row * 22
            content.append(f'<rect x="{x}" y="{top}" width="{width}" height="11" rx="5" fill="#253047"/>')
            content.append(f'<rect x="{x}" y="{top}" width="{width * score / 100:.2f}" height="11" rx="5" fill="{color}"/>')
            content.append(label(536, top + 11, f"{score:.1f}", "value", "start"))
    content.append('<rect x="36" y="306" width="18" height="10" rx="4" fill="#b4a1ff"/>')
    content.append(label(61, 315, "First turns (n = 6)", "detail"))
    content.append('<rect x="248" y="306" width="18" height="10" rx="4" fill="#4edbd0"/>')
    content.append(label(273, 315, "Follow-ups (n = 2)", "detail"))
    return svg(590, 341, "Pilot first-turn and follow-up scores",
               "Each model has two bars on a 0–100 scale: six first turns and two follow-ups. "
               "Both follow-ups belong to one three-turn safety scenario.", content)


def leaderboard(data):
    cohort = data["cohort"]
    total = cohort["turn_count"]
    bank_size = cohort["full_bank_turns"]
    profiles = data["profiles"]
    scores = bank_scores(data)
    counts = Counter()
    for case in cohort["cases"]:
        counts[case["bank"]] += case["turn_count"]
    lines = [
        "# Leaderboard", "",
        "## Public demo pilot", "",
        f"Each profile attempted **{total} of {bank_size:,} prompts ({total / bank_size:.1%})** across "
        f"**{len(cohort['cases'])} scenarios** on PulseLoop’s synthetic demo fixture. The three profiles "
        f"produced {len(profiles) * total} evaluated turns. The broader pilot selects {cohort['selected_pilot_turns']} prompts.",
        "",
        "!!! note \"Unranked comparison\"",
        "    The runs used the same prompts, but app builds, tool access, and demo generation times differed. "
        "Scores are historical and precede any overrides for pending critical flags. "
        "A generation failure contributes zero. Median time includes the observed end-to-end response time.",
        "",
        "| Model | Score / 100 | Errors | Pending critical turns |",
        "| --- | ---: | ---: | ---: |",
    ]
    for profile in profiles:
        lines.append(
            f"| {profile['label']} | {profile['overall_score']:.2f} | {profile['runtime_errors']} | "
            f"{profile['critical_turns_pending']} |"
        )
    lines.extend([
        "", "## Performance by area", "",
        "The radar uses the four question-bank groups. The single activity turn asked about oxygen, and the single "
        "app behavior turn asked about setting a reminder. The four sleep and recovery turns include one three-turn "
        "safety conversation, so they contribute half of the overall turn average.", "",
        "![Radar chart of all three pilot model profiles across the four question-bank groups.]"
        "(assets/pilot-radar.svg){ .bench-figure }", "",
        "| Model | " + " | ".join(f"{name} (n = {counts[key]})" for key, name in GROUPS.items()) + " |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    for profile in profiles:
        values = scores[profile["id"]]
        lines.append(f"| {profile['label']} | " + " | ".join(f"{values[key]:.2f}" for key in GROUPS) + " |")
    lines.extend([
        "", "## First turns and follow-ups", "",
        "Each profile attempted six first turns and two follow-ups. Both follow-ups came from the same safety "
        "scenario. The follow-up mean describes performance in that conversation.", "",
        "![Bar chart of first-turn and follow-up scores for all three pilot profiles.]"
        "(assets/pilot-follow-ups.svg){ .bench-figure }", "",
        "| Model | First turns (n = 6) | Follow-ups (n = 2) |",
        "| --- | ---: | ---: |",
    ])
    for profile in profiles:
        first, follow_up = position_scores(profile)
        lines.append(f"| {profile['label']} | {first:.2f} | {follow_up:.2f} |")
    lines.extend([
        "", "## What the pilot surfaced", "",
        "- The demo had both daytime naps and an overnight session. The app context and its daily lookup "
        "returned different naps for an overnight question. Keep the sleep scores in the context of that app defect.",
        "- GPT-6.2 Sol used five app calls. Gemma and Apple’s macOS run had context-only access. "
        "The separate iOS Simulator attempt for Apple encountered eight runtime failures and is outside the table.",
        "- Chart rendering, verified external citations, and actions requiring confirmation need the other pilot tracks.",
        "", "## Run details", "",
        "| Model | Runtime and access | Tool calls | Median time |",
        "| --- | --- | ---: | ---: |",
    ])
    for profile in profiles:
        lines.append(
            f"| {profile['label']} | {profile['profile']} | {profile['tool_calls']} | "
            f"{profile['median_response_seconds']:.2f} s |"
        )
    lines.extend([
        "", "The public score file includes the evaluated case IDs, per-turn dimensions, runtime metadata, and "
        "pending flags. [Pilot scores and recorded settings]"
        "(https://github.com/PulseLoopOS/CoachBench/blob/main/results/v1-pilot.json)", "",
        "## Ranked results", "",
        "Ranked submissions are pending. A run qualifies after it uses the required cases, a reproducible public "
        "fixture, equivalent capabilities for shared-capability comparisons, and adjudicated critical failures. "
        "[Ranking methodology](methodology.md)", "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that the committed documentation is current.")
    args = parser.parse_args()
    data = read_json(RESULTS)
    validate_results(data)
    outputs = {
        "docs/leaderboard.md": leaderboard(data),
        "docs/assets/pilot-radar.svg": radar(data),
        "docs/assets/pilot-follow-ups.svg": follow_up_chart(data),
    }
    for relative, content in outputs.items():
        path = ROOT / relative
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                parser.error(f"{relative} is out of date. Run python3 -B scripts/build_leaderboard.py.")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Pilot verified: {data['cohort']['turn_count']} turns per profile, {len(data['profiles'])} profiles")


if __name__ == "__main__":
    main()
