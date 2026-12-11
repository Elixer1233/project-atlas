"""Lookup tool for the Black Box handover.
Usage: python candidate/black-box/lookup.py [brief|verified|unchecked|false|changes|code|next|search WORD]"""
import json
import sys
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "handover.json").read_text(encoding="utf-8"))
SECTIONS = {
    "verified": "verified_facts",
    "unchecked": "unchecked_claims",
    "false": "outdated_or_false",
    "changes": "workcell_changes",
    "code": "code_map",
    "next": "next_actions",
}


def fmt(item):
    if isinstance(item, str):
        return "- " + item
    lines = []
    for i, (k, v) in enumerate(item.items()):
        lines.append(("- " if i == 0 else "  ") + f"{k}: {v}")
    return "\n".join(lines)


def show(name):
    print(f"\n== {name.upper().replace('_', ' ')} ==")
    for item in DATA[name]:
        print(fmt(item))


cmd = sys.argv[1] if len(sys.argv) > 1 else "brief"
if cmd == "brief":
    print(DATA["title"], "| updated", DATA["last_updated"])
    print(DATA["how_to_use"])
    for key in SECTIONS.values():
        show(key)
elif cmd in SECTIONS:
    show(SECTIONS[cmd])
elif cmd == "search":
    term = " ".join(sys.argv[2:]).lower()
    for key in SECTIONS.values():
        for item in DATA[key]:
            if term in json.dumps(item).lower():
                print(f"[{key}]")
                print(fmt(item))
else:
    print(__doc__)