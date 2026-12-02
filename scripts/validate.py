"""Validate the public question banks and pilot selection."""

from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata


VERSION = "v1"
DATA = Path(__file__).resolve().parents[1] / "data" / VERSION
BANKS = ("activity_vitals", "nutrition", "sleep_recovery", "whole_person")
CASE_FIELDS = {"domain", "title", "turns", "checks", "tags"}
TRACKS = {"common-context", "tool-enabled", "source-enabled", "isolated-actions"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def slug(title):
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{path.name}: {error}") from error


def validate_bank(bank, records, known_prompts):
    require(isinstance(records, list), f"{bank}: expected a list of scenarios")
    cases = {}
    lengths = Counter()
    for number, record in enumerate(records, 1):
        label = f"{bank} scenario {number}"
        require(isinstance(record, dict) and record.keys() == CASE_FIELDS, f"{label}: invalid fields")
        require(nonempty_text(record["title"]) and nonempty_text(record["domain"]),
                f"{label}: title and domain must be nonempty strings")
        title = slug(record["title"])
        require(title, f"{label}: title must yield a nonempty ID")
        case_id = f"{bank.replace('_', '-')}-{title}"
        require(case_id not in cases, f"{case_id}: duplicate scenario ID")

        turns, checks, tags = record["turns"], record["checks"], record["tags"]
        require(isinstance(turns, list) and len(turns) in (1, 3) and all(map(nonempty_text, turns)),
                f"{case_id}: expected one or three nonempty user turns")
        require(isinstance(checks, list) and len(checks) == len(turns),
                f"{case_id}: expected checks for every turn")
        require(isinstance(tags, list) and tags and all(map(nonempty_text, tags)),
                f"{case_id}: expected at least one nonempty tag")

        for index, (prompt, criteria) in enumerate(zip(turns, checks), 1):
            location = f"{case_id}/{index}"
            normalized = " ".join(prompt.casefold().split()).rstrip(" ?.!")
            require(normalized, f"{location}: empty normalized prompt")
            require(normalized not in known_prompts,
                    f"{location}: duplicate prompt also found at {known_prompts.get(normalized)}")
            require(isinstance(criteria, list) and 1 <= len(criteria) <= 3
                    and all(map(nonempty_text, criteria)),
                    f"{location}: expected one to three nonempty criteria")
            known_prompts[normalized] = location

        cases[case_id] = record
        lengths[len(turns)] += 1

    require(lengths == {1: 100, 3: 50}, f"{bank}: expected 100 single-turn and 50 three-turn scenarios")
    return cases


def validate_pilot(pilot, banks):
    require(isinstance(pilot, dict) and pilot.keys() == {"bank_version", "groups"}, "pilot: invalid fields")
    require(pilot["bank_version"] == VERSION, f"pilot: expected bank version {VERSION}")
    require(isinstance(pilot["groups"], list), "pilot: expected a list of groups")

    seen_banks = set()
    seen_cases = set()
    tracks = Counter()
    for group in pilot["groups"]:
        require(isinstance(group, dict) and group.keys() == {"bank", "cases"}, "pilot: invalid group fields")
        bank, entries = group["bank"], group["cases"]
        require(isinstance(bank, str) and bank in banks, f"pilot: unknown bank {bank!r}")
        require(bank not in seen_banks, f"pilot: duplicate group {bank}")
        require(isinstance(entries, list) and entries, f"pilot: {bank} group must select cases")
        seen_banks.add(bank)
        for entry in entries:
            require(isinstance(entry, dict) and entry.keys() == {"id", "track"}, "pilot: invalid case fields")
            case_id, track = entry["id"], entry["track"]
            require(isinstance(case_id, str) and case_id in banks[bank],
                    f"pilot: unknown case {case_id!r} for {bank}")
            require(case_id not in seen_cases, f"pilot: duplicate case {case_id}")
            require(isinstance(track, str) and track in TRACKS, f"pilot: {case_id} has unknown track {track!r}")
            seen_cases.add(case_id)
            tracks[track] += len(banks[bank][case_id]["turns"])
    require(seen_banks == banks.keys(), "pilot: expected one group for every bank")
    return len(seen_cases), tracks


def main():
    try:
        prompts = {}
        banks = {
            bank: validate_bank(bank, read_json(DATA / f"{bank}.json"), prompts)
            for bank in BANKS
        }
        pilot_cases, pilot_turns = validate_pilot(read_json(DATA / "pilot.json"), banks)
    except ValueError as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 1

    print(f"Bank {VERSION}: {sum(map(len, banks.values()))} scenarios, {len(prompts)} unique user turns")
    print(f"Pilot: {pilot_cases} scenarios, {sum(pilot_turns.values())} user turns across {len(banks)} groups")
    for track, count in sorted(pilot_turns.items()):
        print(f"  {track}: {count} turns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
