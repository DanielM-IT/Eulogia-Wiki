"""Write the catalogue pages in docs/catalogues/ from data/*.csv.

    python scripts/generate_catalogues.py

Run import_server_data.py first to refresh the data. Don't edit the pages by hand: they are overwritten.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "catalogues"


def read(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def cell(value: str) -> str:
    return value.replace("|", "\\|").replace("<", "&lt;").strip() or "—"


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join([f"**{cell(r[0])}**", *map(cell, r[1:])]) + " |" for r in rows]
    return "\n".join(lines)


def grouped(rows: list[dict[str, str]], key: str) -> dict[str, list[dict[str, str]]]:
    out: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        out[row[key]].append(row)
    return out


def write(name: str, *parts: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n\n".join(p.strip() for p in parts if p) + "\n", encoding="utf-8", newline="\n")
    print(f"WROTE docs/catalogues/{name}")


def creatures() -> int:
    rows = read("creatures.csv")
    sections = grouped(rows, "Section")
    order = ["Land mammals", "Birds", "Reptiles and amphibians", "Sea life", "Insects, spiders and small creatures",
             "Dinosaurs", "The End"]
    if set(order) != set(sections):
        raise SystemExit(f"Creature sections changed: {sorted(sections)}")
    parts = ["# Creatures", f"Eulogia adds {len(rows)} kinds of wild creature. This list says where each one lives and when it is about. "
             "For breeding, taming and jars, read [Wildlife](../skills/wildlife.md)."]
    for section in order:
        body = [[r["Name"], r["Where"], r["When"] or "Any time", r["Notes"]] for r in sections[section]]
        parts += [f"## {section} ({len(body)})", table(["Creature", "Where", "When", "Notes"], body)]
    write("creatures.md", *parts)
    return len(rows)


def pets() -> int:
    rows = read("pets.csv")
    intro = {"Cubees": "See them all in game with `/cubees`.", "Elites": "Each one can drop from the elite monster of the same name.", "Friends": ""}
    parts = ["# Pets", f"All {len(rows)} pets. How they work is on the [Pets guide](../skills/pets.md)."]
    for group in ("Cubees", "Friends", "Elites"):
        body = [[r["Name"], r["Role"], r["What it does"], r["Where to get it"]] for r in rows if r["Group"] == group]
        if group != "Cubees":
            body = [[r[0], r[2], r[3]] for r in body]
        head = ["Pet", "Role", "What it does", "Where to get it"] if group == "Cubees" else ["Pet", "What it does", "Where to get it"]
        parts += [f"## {group} ({len(body)})", intro[group], table(head, body)]
    write("pets.md", *parts)
    return len(rows)


def fish() -> int:
    rows = read("fish.csv")
    body = [[r["Name"], r["Where"], r["Size"], r["Minigame"], r["Contest points"]] for r in rows]
    write("fish.md", "# Fish", "Every fish you can catch with a rod, where it bites and how hard the minigame is. "
          "How fishing works is on the [Fishing guide](../skills/fishing.md).",
          table(["Fish", "Where", "Size", "Minigame", "Contest points"], body))
    return len(rows)


def cooking() -> int:
    rows = read("cooking.csv")
    parts = ["# Cooking recipes", f"All {len(rows)} dishes and drinks, by station. `/cookbook` shows the same in game. "
             "How the stations work is on the [Cooking guide](../skills/cooking.md)."]
    for station, items in grouped(rows, "Station").items():
        body = [[r["Dish"], r["Cooking level"] if r["Cooking level"] != "0" else "From the start", r["Ingredients"]] for r in items]
        parts += [f"## {station} ({len(body)})", table(["Dish", "Cooking level", "Ingredients"], body)]
    write("cooking.md", *parts)
    return len(rows)


def recipes() -> int:
    rows = read("recipes.csv")
    names = {"Gear": "Gear and weapons", "Tools": "Tools and stations", "Jewelry": "Jewellery", "Decor": "Decoration and building", "Food": "Food and seeds"}
    sections = grouped(rows, "Category")
    if set(names) != set(sections):
        raise SystemExit(f"Recipe categories changed: {sorted(sections)}")
    parts = ["# Crafting recipes", f"{len(rows)} Eulogia recipes: what goes in and where you make it. `/recipebook` shows how to lay each one out."]
    for key, title in names.items():
        items = sections[key]
        unlocks = any(r["Unlocks"] for r in items)
        head = ["Item", "Made at", "Ingredients"] + (["Needs"] if unlocks else [])
        body = [[r["Result"], r["Station"], r["Ingredients"]] + ([r["Unlocks"]] if unlocks else []) for r in items]
        parts += [f"## {title} ({len(body)})", table(head, body)]
    write("recipes.md", *parts)
    return len(rows)


def skills() -> int:
    rows = read("skills.csv")
    body = [[r["Skill"], r["How to level it"].rstrip(".") + ".", r["Stats"], r["Perks"]] for r in rows]
    write("skills.md", "# Skill list", f"All {len(rows)} skills. Each goes up to level 50. Read the [Skills guide](../skills/skills.md) for how they work.",
          table(["Skill", "How to level it", "Stats it raises", "Perks"], body))
    return len(rows)


def collections() -> int:
    rows = read("collections.csv")
    parts = ["# Collection list", f"{len(rows)} collections and what each one asks for. A few secret ones are left out: finding them is the point. "
             "How collections pay is on the [Collections guide](../economy/collections.md)."]
    for group, items in grouped(rows, "Group").items():
        body = [[r["Collection"], r["Goal"], r["Tiers"], f"{int(r['Last tier at']):,}"] for r in items]
        parts += [f"## {group} ({len(body)})", table(["Collection", "Goal", "Tiers", "Last tier at"], body)]
    write("collections.md", *parts)
    return len(rows)


def main() -> None:
    n = {f.__name__: f() for f in (creatures, pets, fish, cooking, recipes, skills, collections)}
    write("index.md", "# Catalogues", "Complete lists, taken from the server's own settings.",
          table(["List", "What's in it"], [
              ["Creatures", f"[{n['creatures']} wild creatures](creatures.md): where and when to find them"],
              ["Bosses", "[Every boss](bosses.md): where it lives and what it needs"],
              ["Pets", f"[{n['pets']} pets](pets.md): what they do and how to get them"],
              ["Fish", f"[{n['fish']} fish](fish.md): waters, sizes and minigames"],
              ["Cooking recipes", f"[{n['cooking']} dishes and drinks](cooking.md) by station"],
              ["Crafting recipes", f"[{n['recipes']} recipes](recipes.md) by kind"],
              ["Skills", f"[{n['skills']} skills](skills.md) with their stats and perks"],
              ["Collections", f"[{n['collections']} collections](collections.md) and their goals"],
              ["Enchantments", "[163 custom enchantments](../enchantments/list.md)"],
          ]))


if __name__ == "__main__":
    main()
