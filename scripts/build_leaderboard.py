"""Validate the recorded benchmark results and generate the score pages and figures."""

import argparse
from collections import Counter
from html import escape
from math import cos, isclose, isfinite, sin, tau
from pathlib import Path
from statistics import mean

from build_coverage import BANK_NAMES, DOMAINS, load_coverage
from leaderboard_radar import render_radar
from validate import BANKS, DATA, VERSION, read_json, require, validate_bank, validate_pilot


ROOT = Path(__file__).resolve().parents[1]
PILOT_PROFILES = {"gpt-6.2-sol", "gemma3-4b", "apple-on-device-macos"}
COHORTS = {
    "hosted": ("Hosted", (
        ("gpt-6.2-sol", "gpt-6.2-sol", "GPT-6.2 Sol", "#b4a1ff"),
        ("gpt-6.1-terra", "gpt-6.1-terra", "GPT-6.1 Terra", "#7ee6a9"),
    )),
    "local": ("Local", (
        ("gemma", "gemma3:4b", "Gemma 3 4B", "#4edbd0"),
        ("apple", "apple-on-device", "Apple on-device (macOS)", "#ffc276"),
    )),
}
MEAN = "mean_before_critical_0_to_100"
TURN_TYPES = {"first_turn": ("First turns", 600), "follow_up": ("Follow-ups", 400)}
SVG_CSS = """
text { font: 15px Inter, system-ui, sans-serif; fill: #edf0ff }
.label { font-size: 16px; font-weight: 650 }
.muted { font-size: 13px; fill: #aab5d1 }
.value { font-weight: 700; font-variant-numeric: tabular-nums }
.grid { stroke: #354059; fill: none }
"""


def validate_pilot_results(data):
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
    require(len(profiles) == len(PILOT_PROFILES) and {p["id"] for p in profiles} == PILOT_PROFILES, "unexpected pilot profiles")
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


def svg(width, height, title, description, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        f"<style>{SVG_CSS}</style>",
        f'<rect width="{width}" height="{height}" rx="18" fill="#101522"/>',
        *body,
        "</svg>",
        "",
    ])


def text(x, y, content, style="", anchor="start"):
    return f'<text x="{x}" y="{y}" class="{style}" text-anchor="{anchor}">{escape(content)}</text>'


def polygon(points, attributes):
    pairs = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return f'<polygon points="{pairs}" {attributes}/>'


def marker(x, y, color, solid):
    offsets = ((-4, -4), (4, -4), (4, 4), (-4, 4)) if solid else ((0, -5), (5, 0), (0, 5), (-5, 0))
    return polygon(((x + dx, y + dy) for dx, dy in offsets), f'fill="{color}"')


def radar(profiles):
    cx, cy, radius = 300, 235, 124
    axes = ((0, -1), (1, 0), (0, 1), (-1, 0))

    def point(axis, value):
        x, y = axis
        return cx + x * radius * value / 100, cy + y * radius * value / 100

    body = [polygon((point(axis, tick) for axis in axes), 'class="grid"') for tick in (25, 50, 75, 100)]
    for axis in axes:
        x, y = point(axis, 100)
        body.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" class="grid"/>')

    directions = (
        (300, 67, "middle", ("Activity & vitals",)),
        (443, 230, "start", ("Nutrition",)),
        (300, 388, "middle", ("Sleep & recovery",)),
        (155, 210, "end", ("Cross-domain &", "app behavior")),
    )
    for x, y, anchor, lines in directions:
        for index, line in enumerate(lines):
            body.append(text(x, y + 19 * index, line, "label", anchor))
        body.append(text(x, y + 19 * len(lines), "250 assessed turns", "muted", anchor))

    for index, profile in enumerate(profiles):
        name, color = profile["label"], profile["color"]
        solid = index == 0
        dash = "none" if solid else "5 4"
        attributes = f'stroke="{color}" stroke-width="2.5" stroke-dasharray="{dash}"'
        points = [point(axis, profile["banks"][key][MEAN]) for axis, key in zip(axes, BANK_NAMES)]
        body.append(polygon(points, f'fill="{color}" fill-opacity=".065" {attributes}'))
        body.extend(marker(x, y, color, solid) for x, y in points)
        x = 118 + 184 * index
        body.append(f'<line x1="{x}" y1="451" x2="{x + 28}" y2="451" {attributes}/>')
        body.append(marker(x + 14, 451, color, solid))
        body.append(text(x + 38, 456, name))
    body.append(text(300, 428, "0–100 score · rings every 25 points", "muted", "middle"))
    return svg(600, 480, "Scores by benchmark area",
               "Four axes show 250 assessed turns each. The legend identifies the profiles.", body)


def follow_ups(profiles):
    left, width = 186, 332
    body = []
    for tick in range(0, 101, 25):
        x = left + width * tick / 100
        for start in (55, 178):
            body.append(f'<line x1="{x}" y1="{start}" x2="{x}" y2="{start + 82}" class="grid"/>')
        body.append(text(x, 289, str(tick), "muted", "middle"))
    for stage, (key, (stage_title, count)) in enumerate(TURN_TYPES.items()):
        top = 39 + 123 * stage
        body.append(text(27, top, f"{stage_title} · {count} assessed turns", "label"))
        for index, profile in enumerate(profiles):
            name, color = profile["label"], profile["color"]
            y = top + 26 + 37 * index
            score = profile["turn_types"][key][MEAN]
            body.append(text(27, y + 16, name))
            body.append(f'<rect x="{left}" y="{y}" width="{width}" height="20" rx="5" fill="#253047"/>')
            body.append(f'<rect x="{left}" y="{y}" width="{width * score / 100:.2f}" height="20" rx="5" fill="{color}"/>')
            body.append(text(left + width + 13, y + 16, f"{score:.2f}", "value"))
    return svg(600, 310, "First-turn and follow-up scores",
               "Each profile has scores for 600 first turns and 400 follow-ups. Follow-ups use each profile’s own "
               "earlier replies. Exact scores are in the table.", body)


def domain_radar_panel(profiles, bank, bank_title, domains, top):
    center_x, center_y, radius = 300, top + 134, 66
    axes = [(sin(tau * index / len(domains)), -cos(tau * index / len(domains)))
            for index in range(len(domains))]

    def point(axis, score):
        x, y = axis
        return center_x + radius * x * score / 100, center_y + radius * y * score / 100

    body = [text(center_x, top + 26, bank_title, "label", "middle")]
    body.extend(polygon((point(axis, tick) for axis in axes), 'class="grid"') for tick in (25, 50, 75, 100))
    for axis, (domain_title, count) in zip(axes, domains.values()):
        x, y = point(axis, 100)
        body.append(f'<line x1="{center_x}" y1="{center_y}" x2="{x:.2f}" y2="{y:.2f}" class="grid"/>')
        horizontal, vertical = axis
        anchor = "middle"
        if abs(horizontal) > .1:
            anchor = "start" if horizontal > 0 else "end"
            x += 12 * (1 if horizontal > 0 else -1)
        if vertical < -.2:
            y -= 21
        else:
            y += 13 if vertical > .8 else 5
        body.append(text(round(x), round(y), domain_title, "label", anchor))
        body.append(text(round(x), round(y + 15), f"{count} turns", "muted", anchor))
    for index, profile in enumerate(profiles):
        color = profile["color"]
        solid = index == 0
        dash = "none" if solid else "5 4"
        points = [point(axis, profile["domains"][f"{bank}/{domain}"][MEAN])
                  for axis, domain in zip(axes, domains)]
        body.append(polygon(points, f'fill="{color}" fill-opacity=".065" stroke="{color}" '
                             f'stroke-width="2.5" stroke-dasharray="{dash}"'))
        body.extend(marker(x, y, color, solid) for x, y in points)
    return body


def domain_radars(profiles, groups):
    body = []
    for index, (bank, domains) in enumerate(groups.items()):
        top = index * 246 + 8
        body.append(f'<rect x="16" y="{top}" width="568" height="238" rx="14" fill="#151c2c"/>')
        body.extend(domain_radar_panel(profiles, bank, BANK_NAMES[bank], domains, top))
    for index, profile in enumerate(profiles):
        name, color = profile["label"], profile["color"]
        x = 126 + index * 185
        dash = "none" if index == 0 else "5 4"
        body.append(f'<line x1="{x}" y1="1013" x2="{x + 28}" y2="1013" stroke="{color}" '
                    f'stroke-width="2.5" stroke-dasharray="{dash}"/>')
        body.append(marker(x + 14, 1013, color, index == 0))
        body.append(text(x + 39, 1018, name))
    body.append(text(300, 1041, "0–100 score · rings every 25 points", "muted", "middle"))
    return svg(600, 1058, "Scores across 17 benchmark domains",
               "Four radar panels compare the profiles across 17 domains. Each axis is labeled with its number "
               "of assessed turns per profile. Exact scores are in the domain table.", body)


def load_cohort(result, entries, total, groups):
    data = read_json(result)
    require(data["bank_version"] == VERSION, f"{result.name}: bank version mismatch")
    captures = data["capture"]["profiles"]
    profiles = data["judge"]["profiles"]
    require(len(profiles) == len(entries), f"{result.name}: unexpected profile count")
    require(set(captures) == {entry[0] for entry in entries}, f"{result.name}: unexpected capture profiles")

    output = []
    for index, (capture_id, model, name, color) in enumerate(entries, 1):
        profile = profiles[f"profile-{index}"]
        require(profile["model"] == model, f"{name}: unexpected model")
        capture = captures[capture_id]
        overall = profile["overall"]
        require(overall["assessed_turns"] == capture["turns"] == total["turns"], f"{name}: incomplete turns")
        require(profile["scenarios"]["assessed"] == capture["complete_scenarios"] == total["scenarios"],
                f"{name}: incomplete scenarios")
        require(capture["follow_ups"] == total["followups"], f"{name}: incomplete follow-ups")
        require(overall["response_errors"] == capture["errors"], f"{name}: mismatched response failures")
        require(type(capture["errors"]) is int and 0 <= capture["errors"] <= capture["turns"],
                f"{name}: invalid response failure count")
        require(overall["secondary_reviewed_turns"] == capture["success"] == capture["turns"] - capture["errors"],
                f"{name}: incomplete second reviews")
        median = capture["median_end_to_end_seconds"]
        p95 = capture["p95_end_to_end_seconds"]
        require(all(type(value) in (int, float) and isfinite(value) for value in (median, p95))
                and 0 <= median <= p95, f"{name}: invalid turn times")
        require(profile["banks"].keys() == groups.keys(), f"{name}: missing or unexpected banks")
        expected_domains = {f"{bank}/{domain}" for bank, domains in groups.items() for domain in domains}
        require(set(profile["domains"]) == expected_domains, f"{name}: missing or unexpected domains")
        require(profile["turn_types"].keys() == TURN_TYPES.keys(), f"{name}: missing or unexpected turn types")
        sections = [
            (overall, total["turns"]),
            *((profile["banks"][bank], sum(count for _, count in domains.values()))
              for bank, domains in groups.items()),
            *((profile["domains"][f"{bank}/{domain}"], count)
              for bank, domains in groups.items() for domain, (_, count) in domains.items()),
            *((profile["turn_types"][kind], count) for kind, (_, count) in TURN_TYPES.items()),
        ]
        for section, count in sections:
            require(section["assessed_turns"] == count, f"{name}: incorrect section size")
            require(type(section[MEAN]) in (int, float) and 0 <= section[MEAN] <= 100,
                    f"{name}: invalid score")
        for dimension in ("banks", "domains", "turn_types"):
            score_sum = sum(row[MEAN] * row["assessed_turns"] for row in profile[dimension].values())
            require(isclose(overall[MEAN], score_sum / total["turns"], abs_tol=1e-8),
                    f"{name}: {dimension} scores do not match overall score")
        output.append({**profile, "label": name, "color": color, "capture": capture})
    return output


def leaderboard(profiles, total):
    lines = [
        "# Leaderboard", "",
        f'{total["turns"]:,} turns per profile · [Methodology](methodology.md)', "",
        "| Model | Score / 100 | Failure rate | Median time | P95 time |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for profile in profiles:
        capture = profile["capture"]
        failure_rate = capture["errors"] / capture["turns"]
        lines.append(
            f'| {profile["label"]} | {profile["overall"][MEAN]:.2f} | {failure_rate:.1%} | '
            f'{capture["median_end_to_end_seconds"]:.2f} s | {capture["p95_end_to_end_seconds"]:.2f} s |'
        )
    lines.extend([
        "", "Times are end to end and include failed turns.", "",
        "![Radar comparing all four models across activity and vitals, nutrition, sleep and recovery, "
        "and cross-domain app behavior.](assets/leaderboard-radar.svg){ .bench-figure }", "",
        "[Hosted breakdown](hosted-cohort.md) · [Local breakdown](local-cohort.md)", "",
    ])
    return "\n".join(lines)


def breakdown(track, title, profiles, groups):
    names = " | ".join(profile["label"] for profile in profiles)
    lines = [
        f"# {title} scores", "",
        "1,000 turns per profile · Context-only demo", "",
        "| Model | Score / 100 | First turns | Follow-ups | Errors | Median |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for profile in profiles:
        score = profile["overall"][MEAN]
        first = profile["turn_types"]["first_turn"][MEAN]
        follow = profile["turn_types"]["follow_up"][MEAN]
        capture = profile["capture"]
        lines.append(f'| {profile["label"]} | {score:.2f} | {first:.2f} | {follow:.2f} | '
                     f'{capture["errors"]} | {capture["median_end_to_end_seconds"]:.2f} s |')
    lines.extend([
        "", "## Domain scores", "",
        f"| Domain | Turns per profile | {names} |",
        "| --- | ---: | ---: | ---: |",
    ])
    for bank, domains in groups.items():
        for domain, (name, count) in domains.items():
            scores = " | ".join(f'{profile["domains"][f"{bank}/{domain}"][MEAN]:.2f}' for profile in profiles)
            lines.append(f"| {name} | {count} | {scores} |")
    lines.extend([
        "",
        f"[Area radar](assets/{track}-cohort-radar.svg) · "
        f"[Domain radars](assets/{track}-cohort-domains.svg) · "
        f"[Follow-up chart](assets/{track}-cohort-follow-ups.svg) · "
        f"[Results JSON](https://github.com/PulseLoopOS/CoachBench/blob/main/results/{VERSION}-{track}-context.json)",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that the committed documentation is current.")
    args = parser.parse_args()
    validate_pilot_results(read_json(ROOT / f"results/{VERSION}-pilot.json"))
    total, coverage, *_ = load_coverage()
    groups = {bank: {domain: (DOMAINS[domain][0], counts["turns"]) for domain, counts in domains.items()}
              for bank, (_, domains) in coverage.items()}
    cohorts = {track: load_cohort(ROOT / f"results/{VERSION}-{track}-context.json", entries, total, groups)
               for track, (_, entries) in COHORTS.items()}
    profiles = sorted((profile for group in cohorts.values() for profile in group),
                      key=lambda profile: -profile["overall"][MEAN])
    series = [(profile["label"], profile["color"], [profile["banks"][key][MEAN] for key in BANK_NAMES])
              for profile in profiles]
    outputs = {
        "docs/leaderboard.md": leaderboard(profiles, total),
        "docs/assets/leaderboard-radar.svg": render_radar(series),
    }
    for track, profiles in cohorts.items():
        outputs[f"docs/{track}-cohort.md"] = breakdown(track, COHORTS[track][0], profiles, groups)
        outputs[f"docs/assets/{track}-cohort-radar.svg"] = radar(profiles)
        outputs[f"docs/assets/{track}-cohort-domains.svg"] = domain_radars(profiles, groups)
        outputs[f"docs/assets/{track}-cohort-follow-ups.svg"] = follow_ups(profiles)
    for relative, content in outputs.items():
        path = ROOT / relative
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                parser.error(f"{relative} is out of date. Run python3 -B scripts/build_leaderboard.py.")
        else:
            path.write_text(content, encoding="utf-8")
    print(f"Scores verified: {sum(map(len, cohorts.values()))} profiles, {total['turns']:,} turns each")


if __name__ == "__main__":
    main()
