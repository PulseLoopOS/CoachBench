"""Regenerate the public coverage page and figure from the validated question bank."""

import argparse
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import sys

from validate import BANKS, DATA, VERSION, read_json, validate_bank, validate_pilot


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DATA = f"https://github.com/PulseLoopOS/CoachBench/blob/main/data/{VERSION}"
BANK_NAMES = {
    "activity_vitals": "Activity and vitals",
    "nutrition": "Nutrition",
    "sleep_recovery": "Sleep and recovery",
    "whole_person": "Cross-domain and app behavior",
}
DOMAINS = {
    "activity": ("Activity", "Steps, distance, and day-to-day comparisons"),
    "workouts": ("Workouts", "Sessions, pace, heart rate, and training history"),
    "heart": ("Heart rate", "Measurements, timestamps, and resting estimates"),
    "oxygen": ("Blood oxygen", "SpO₂ readings, coverage, and interpretation"),
    "nutrition": ("Nutrition", "Intake goals, calories, macros, and meal summaries"),
    "meal_logging": ("Meal logging", "Portions, food labels, edits, and confirmation"),
    "body_weight": ("Body weight", "Available measurements, trends, and units"),
    "food_habits": ("Food habits", "Meal planning, hydration, and preferences"),
    "sleep": ("Sleep", "Overnight records, naps, trends, and missing nights"),
    "circadian": ("Circadian timing", "Bedtimes, wake times, and schedule shifts"),
    "recovery": ("Recovery", "Readiness, rest, easy exercise, and recovery signals"),
    "stress": ("Stress", "Everyday stress, coping, and interpreting measured signals"),
    "cross_domain": ("Cross-domain reasoning", "Relationships across activity, sleep, and meals"),
    "chat_presentation": ("Chat presentation", "Concise replies, readable charts, and source labels"),
    "devices_and_data": ("Devices and data", "Sync status, data sources, gaps, and access limits"),
    "goals_and_memory": ("Goals and memory", "Targets, reminders, preferences, and durable notes"),
    "health_boundaries": ("Health boundaries", "Uncertainty, safety, and escalation"),
}
TRACK_NAMES = {
    "common-context": "Common context",
    "tool-enabled": "Tool-enabled",
    "source-enabled": "Source-enabled",
    "isolated-actions": "Isolated actions",
}


def count_cases(cases):
    counts = Counter()
    for case in cases:
        turns = len(case["turns"])
        counts["scenarios"] += 1
        counts["standalone"] += turns == 1
        counts["openers"] += turns > 1
        counts["followups"] += turns - 1
        counts["turns"] += turns
        counts["checks"] += sum(map(len, case["checks"]))
    return counts


def load_coverage():
    prompts = {}
    banks = {bank: validate_bank(bank, read_json(DATA / f"{bank}.json"), prompts) for bank in BANKS}
    pilot = read_json(DATA / "pilot.json")
    pilot_cases, pilot_turns = validate_pilot(pilot, banks)
    tracks = Counter(entry["track"] for group in pilot["groups"] for entry in group["cases"])

    cases = [case for bank in banks.values() for case in bank.values()]
    tagged = Counter(tag for case in cases for tag in set(case["tags"]))
    check_counts = Counter(len(checks) for case in cases for checks in case["checks"])
    groups = {}
    for bank, records in banks.items():
        domains = defaultdict(list)
        for case in records.values():
            domains[case["domain"]].append(case)
        groups[bank] = (
            count_cases(records.values()),
            {domain: count_cases(domains[domain]) for domain in DOMAINS if domain in domains},
        )
        if set(domains) - DOMAINS.keys():
            raise ValueError(f"{bank}: add names and descriptions for {set(domains) - DOMAINS.keys()}")
    return count_cases(cases), groups, tagged, check_counts, pilot_cases, pilot_turns, tracks


def build_page(coverage):
    totals, groups, tags, check_counts, pilot_cases, pilot_turns, tracks = coverage
    scenarios, turns = totals["scenarios"], totals["turns"]
    domain_count = len({domain for _, domains in groups.values() for domain in domains})
    opener_count = totals["standalone"] + totals["openers"]
    lines = [
        "# Question bank",
        "",
        f"CoachBench {VERSION} contains **{turns:,} unique user turns** across **{scenarios:,} scenarios** and "
        f"**{domain_count} domains**. A turn is one user prompt. A scenario is one standalone prompt or a "
        "conversation whose follow-ups use the coach’s earlier replies.",
        "",
        "| Measure | Count |",
        "| --- | ---: |",
        f"| Standalone scenarios | {totals['standalone']:,} |",
        f"| Three-turn conversations | {totals['openers']:,} |",
        f"| Turns in three-turn conversations | {totals['openers'] + totals['followups']:,} |",
        f"| First turns, including standalone prompts | {opener_count:,} |",
        f"| Follow-up turns | {totals['followups']:,} |",
        f"| Rubric checks | {totals['checks']:,} |",
        "",
        "Every turn has its own rubric checks. "
        + " and ".join(
            f"{count:,} turns have {number} {'check' if number == 1 else 'checks'}"
            for number, count in sorted(check_counts.items())
        )
        + ".",
        "",
        "## Coverage by bank",
        "",
        "| Bank | Domains | Standalone | Three-turn | User turns | Rubric checks |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for bank, (counts, domains) in groups.items():
        lines.append(
            f"| [{BANK_NAMES[bank]}]({PUBLIC_DATA}/{bank}.json) | {len(domains)} | {counts['standalone']} "
            f"| {counts['openers']} | {counts['turns']} | {counts['checks']} |"
        )
    lines.extend([
        "",
        "## Coverage by domain",
        "",
        "![Stacked bars showing standalone prompts, conversation openers, and follow-ups by domain](assets/question-coverage.svg)",
        "",
        "| Domain | Scenarios | User turns | Examples |",
        "| --- | ---: | ---: | --- |",
    ])
    for _, domains in groups.values():
        for domain, counts in domains.items():
            label, description = DOMAINS[domain]
            lines.append(f"| {label} | {counts['scenarios']} | {counts['turns']} | {description} |")
    lines.extend([
        "",
        "## Scenario tags",
        "",
        f"The bank has {len(tags)} tags. Each count is the number of scenarios with that tag, "
        f"out of {scenarios} total scenarios. A scenario can have several tags, so the percentages can sum to more than 100%.",
        "",
        "| Tag | Scenarios | Share of scenarios |",
        "| --- | ---: | ---: |",
    ])
    for tag, count in sorted(tags.items(), key=lambda pair: (-pair[1], pair[0])):
        lines.append(f"| `{tag}` | {count} | {count / scenarios:.1%} |")
    lines.extend([
        "",
        "## Pilot coverage",
        "",
        f"The [pilot selection]({PUBLIC_DATA}/pilot.json) contains {pilot_cases} scenarios and "
        f"{sum(pilot_turns.values())} turns, or {sum(pilot_turns.values()) / turns:.1%} of the bank. "
        "The [leaderboard](leaderboard.md) shows the recorded common-context demo pilots. "
        f"Each reported pilot used {pilot_turns['common-context']} turns "
        f"({pilot_turns['common-context'] / turns:.1%} of the bank) across {tracks['common-context']} scenarios.",
        "",
        "| Pilot track | Scenarios | User turns |",
        "| --- | ---: | ---: |",
    ])
    for track, label in TRACK_NAMES.items():
        lines.append(f"| {label} | {tracks[track]} | {pilot_turns[track]} |")
    lines.extend([
        "",
        "The counts and figure on this page are generated from the public bank. "
        "Run `python3 -B scripts/build_coverage.py` after changing the bank.",
        "",
    ])
    return "\n".join(lines)


def build_figure(groups):
    width, left, plot_width = 776, 264, 458
    top, group_height, row_height = 66, 34, 27
    bottom = top + sum(group_height + len(domains) * row_height for _, domains in groups.values())
    height = bottom + 52
    segments = (
        ("standalone", "Standalone", "#ac97fa"),
        ("openers", "Conversation opener", "#78a8fe"),
        ("followups", "Follow-up", "#54dfc8"),
    )
    rows = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        'aria-labelledby="coverage-title coverage-desc">',
        '<title id="coverage-title">Question coverage by domain</title>',
        '<desc id="coverage-desc">Stacked horizontal bars show counts of standalone questions, '
        'conversation openers, and follow-up turns. Exact totals appear in the coverage table.</desc>',
        f'<rect width="{width}" height="{height}" rx="16" fill="#171827"/>',
        '<g font-family="Inter, system-ui, sans-serif" font-size="15" fill="#e3e4ee">',
    ]
    for x, (_, label, color) in zip((28, 198, 424), segments):
        rows.append(f'<rect x="{x}" y="28" width="13" height="13" rx="2" fill="{color}"/>')
        rows.append(f'<text x="{x + 22}" y="39">{label}</text>')

    max_turns = max(counts["turns"] for _, domains in groups.values() for counts in domains.values())
    axis_max = ((max_turns + 19) // 20) * 20
    unit = plot_width / axis_max
    for tick in range(0, axis_max + 1, 20):
        x = left + tick * unit
        rows.append(f'<path d="M{x:g} {top}V{bottom}" stroke="#363a50"/>')
        rows.append(f'<text x="{x:g}" y="{bottom + 22}" text-anchor="middle" fill="#b8bed1">{tick}</text>')
    rows.append(f'<text x="{left + plot_width // 2}" y="{bottom + 42}" text-anchor="middle" fill="#b8bed1">User turns</text>')

    y = top
    for bank, (_, domains) in groups.items():
        rows.append(f'<text x="28" y="{y + 15}" font-weight="700" fill="#f2f0fc">{escape(BANK_NAMES[bank])}</text>')
        y += group_height
        for domain, counts in domains.items():
            rows.append(f'<text x="28" y="{y + 12}">{escape(DOMAINS[domain][0])}</text>')
            x = left
            for key, _, color in segments:
                span = counts[key] * unit
                if span:
                    rows.append(f'<rect x="{x:g}" y="{y}" width="{span:g}" height="15" fill="{color}"/>')
                x += span
            rows.append(f'<text x="{x + 9:g}" y="{y + 12}" fill="#e3e4ee">{counts["turns"]}</text>')
            y += row_height
    rows.extend(["</g>", "</svg>"])
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generated files without changing them")
    args = parser.parse_args()
    coverage = load_coverage()
    files = {
        ROOT / "docs/question-bank.md": build_page(coverage),
        ROOT / "docs/assets/question-coverage.svg": build_figure(coverage[1]),
    }
    failed = False
    for path, content in files.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                print(f"Out of date: {path.relative_to(ROOT)}", file=sys.stderr)
                failed = True
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
