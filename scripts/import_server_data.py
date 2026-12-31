"""Refresh data/*.csv from a copy of the server's plugins folder.

    python scripts/import_server_data.py <plugins folder> <creature finds .txt> <creature list .json> [part ...]

Parts: enchantments creatures pets fish cooking recipes skills collections (all of them when none is named).

The finds file is collection-finds.txt from inside the menu plugin's JAR; the creature list is the maintained
wildlife list. Only player-facing facts are written: no drop chances, no spawn commands, no secret collections.
Afterwards run generate_enchant_docs.py and generate_catalogues.py.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
CODES = re.compile(r"&#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{6}|[&§][0-9a-fk-orxA-FK-ORX]|[\uE000-\uF8FF]|</?[!a-z_#0-9:A-F]+>")


def clean(value: object) -> str:
    return " ".join(CODES.sub("", str(value or "")).split())


def load(path: Path) -> dict:
    return yaml.load(path.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}


def write(name: str, header: list[str], rows: list[list[object]]) -> None:
    with (DATA / name).open("w", encoding="utf-8", newline="") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(header)
        out.writerows(rows)
    print(f"WROTE data/{name}: {len(rows)}")


# ---------------------------------------------------------------- item names
class Names:
    def __init__(self, plugins: Path) -> None:
        self.names: dict[str, str] = {}
        self.unknown: Counter[str] = Counter()
        for path in (plugins / "CraftEngine/resources").rglob("*.yml"):
            if "configuration" not in path.parts:
                continue
            try:
                data = load(path)
            except yaml.YAMLError:
                continue
            for key, section in data.items():
                if str(key).split("#")[0] != "items" or not isinstance(section, dict):
                    continue
                for item, body in section.items():
                    found = self.find(body)
                    if found and "<" not in found and "{" not in found:
                        self.names[str(item)] = found

    def find(self, body: object) -> str:
        if not isinstance(body, dict):
            return ""
        for holder in (body, body.get("data"), body.get("settings")):
            if isinstance(holder, dict):
                for key in ("item_name", "item-name", "custom_name", "custom-name", "display_name", "display-name"):
                    if holder.get(key):
                        return clean(holder[key])
        return ""

    # tags a recipe may name instead of one item
    TAGS = {"planks": "any Planks", "logs": "any Log", "logs_that_burn": "any overworld Log", "small_flowers": "any small Flower",
            "wooden_fences": "any wooden Fence", "wooden_slabs": "any wooden Slab", "wooden_trapdoors": "any wooden Trapdoor"}

    def get(self, raw: str) -> str:
        raw = re.split(r"[\[?]", str(raw).strip())[0].strip()
        if raw.startswith("#"):
            return self.TAGS[raw.split(":")[-1].lstrip("#")]
        item = re.sub(r"^(craftengine|itemsadder|minecraft|mythicmobs)[-:]", "", raw)
        custom = item.replace("__", ":", 1) if "__" in item else item
        if custom in self.names:
            return self.names[custom]
        if ":" in custom:
            self.unknown[raw] += 1
        plain = re.sub(r"^nm_", "", custom.split(":")[-1])
        small = {"of", "the", "and", "on", "a"}
        words = plain.replace("_", " ").split()
        return " ".join(w if w in small and i else w.capitalize() for i, w in enumerate(words))


# ---------------------------------------------------------------- enchantments
def enchantments(plugins: Path) -> None:
    path = DATA / "enchantments.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        header = list(reader.fieldnames or [])
        rows = {row["ID"]: row for row in reader}
    icons = {}
    for row in rows.values():
        parts, marks = [t.strip() for t in row["Targets"].split(",")], row["Compatible Items"].split()
        if len(parts) == len(marks):
            icons.update(zip(parts, marks))
    icons["backpack"] = "🎒"
    changed = Counter()
    seen = set()
    base = plugins / "EcoEnchants/enchants/eulogia"
    for source in sorted(base.rglob("*.yml")):
        data, key = load(source), source.stem
        seen.add(key)
        targets = list(data["targets"])
        text = data.get("description") or []
        summary = clean(" ".join(text) if isinstance(text, list) else text)
        level = ROMAN[int(data["max-level"])]
        row = rows.get(key)
        if row is None:
            if targets != ["backpack"] or data.get("conflicts"):
                raise SystemExit(f"New enchantment {key}: give it a category in this script first")
            row = {name: "" for name in header}
            row.update({"Category": "Backpack", "ID": key, "Incompatible With": "—"})
            rows[key] = row
            changed["new"] += 1
        old_targets = {t.strip() for t in row["Targets"].split(",")}
        if old_targets != set(targets):
            keep = [t for t in (x.strip() for x in row["Targets"].split(",")) if t in targets]
            row["Targets"] = ", ".join(keep + [t for t in targets if t not in keep])
            changed["targets"] += 1
        row["Compatible Items"] = " ".join(icons.get(t.strip(), "•") for t in row["Targets"].split(","))
        for field, value in (("Name", clean(data["display-name"])), ("Summary", summary), ("Max Level", level)):
            if row[field] != value:
                row[field] = value
                changed[field] += 1
        row["Source Path"] = source.relative_to(base).as_posix()
    gone = set(rows) - seen
    if gone:
        raise SystemExit(f"No longer on the server: {sorted(gone)}")
    write("enchantments.csv", header, [[row[h] for h in header] for row in rows.values()])
    print("  changed:", dict(changed))


# ---------------------------------------------------------------- creatures
FAMILIES = [
    ("Oceans", ["Ocean", "Deep Ocean", "Cold Ocean", "Deep Cold Ocean", "Lukewarm Ocean", "Deep Lukewarm Ocean",
                "Warm Ocean", "Frozen Ocean", "Deep Frozen Ocean"]),
    ("Oceans except frozen ones", ["Ocean", "Deep Ocean", "Cold Ocean", "Deep Cold Ocean", "Lukewarm Ocean",
                                   "Deep Lukewarm Ocean", "Warm Ocean"]),
    ("Frozen oceans", ["Frozen Ocean", "Deep Frozen Ocean"]),
    ("Cold oceans", ["Cold Ocean", "Deep Cold Ocean"]),
    ("Lukewarm oceans", ["Lukewarm Ocean", "Deep Lukewarm Ocean"]),
    ("Forests", ["Forest", "Birch Forest", "Old Growth Birch Forest", "Dark Forest"]),
    ("Taigas", ["Taiga", "Old Growth Pine Taiga", "Old Growth Spruce Taiga"]),
    ("Jungles", ["Jungle", "Bamboo Jungle", "Sparse Jungle"]),
    ("Savannas", ["Savanna", "Savanna Plateau", "Windswept Savanna"]),
    ("Badlands", ["Badlands", "Eroded Badlands", "Wooded Badlands"]),
    ("Plains", ["Plains", "Sunflower Plains"]),
    ("Swamps", ["Swamp", "Mangrove Swamp"]),
    ("Oasis", ["Oasis", "Oasis Caves", "Oasis Sand Caves"]),
]


def condense(places: list[str]) -> str:
    left, out = list(dict.fromkeys(p for p in places if p)), []
    for name, members in FAMILIES:
        if all(m in left for m in members):
            out.append(name)
            left = [p for p in left if p not in members]
    return ", ".join(out + left)


def creatures(plugins: Path, finds: Path, listing: Path) -> None:
    ids: set[str] = set()
    for path in (plugins / "MythicMobs").rglob("*.yml"):
        ids |= set(re.findall(r"^([A-Za-z0-9_\-]+):", path.read_text(encoding="utf-8", errors="ignore"), re.M))
    known: dict[str, tuple[str, str]] = {}
    jars: set[str] = set()
    title_of: dict[str, str] = {}
    for line in finds.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        group, member, name, where, when, *_ = line.split("\t") + ["", ""]
        known.setdefault(name.casefold(), (where, when))
        title_of.setdefault(name.casefold(), name)
        if group.startswith("acc_bugs"):
            jars.add(name.casefold())
    alias = {"planting squirrel": "Squirrel", "racoon": "Raccoon", "mahi-mahi": "Mahi Mahi", "stag": "Deer",
             "doe": "Deer", "lioness": "Lion"}
    young = re.compile(r"\b(baby|calf|cub|chick|piglet|hatchling|duckling)\b", re.I)
    table: dict[tuple[str, str], dict] = {}
    young_of: set[str] = set()
    skipped = []
    for entry in json.loads(listing.read_text(encoding="utf-8"))["checks"]:
        if entry["plugin"].startswith("Nests") or entry["title"] in {"Ant Pile", "Bug Rock"} or "No natural spawn" in entry["detail"]:
            continue
        spawn = re.search(r"spawn (\S+)", entry["log"])
        if spawn and spawn[1] not in ids:
            skipped.append(entry["title"])
            continue
        title = re.sub(r"\s*\(.*?\)", "", entry["title"])
        if young.search(title) or re.search(r"\bBaby\b", entry["title"]):
            young_of.add(re.sub(r"\s+", " ", young.sub("", title)).strip().casefold())
            if "duckling" in title.casefold():
                young_of.add("mallard duck")
            continue
        title = alias.get(title.casefold(), title)
        detail = entry["detail"]
        where = re.search(r"Where: (.*?)(?:\. |\.$|$)", detail)
        body = where[1] if where else ""
        when = ", ".join(re.findall(r"\b(by day|at night|not in winter|near water)\b", body))
        body = re.split(r";| \(", body)[0]
        section = entry["plugin"].replace(" (EulogiaPrehistoric)", "")
        section = {"Cavern dinosaurs": "Dinosaurs", "Insects, spiders and other small creatures": "Insects, spiders and small creatures", "End and Nether creatures": "The End"}.get(section, section)
        row = table.setdefault((section, title), {"places": [], "when": when})
        row["places"] += [p.strip() for p in body.split(",")]
    rows = []
    for (section, title), row in table.items():
        where, when = known.get(title.casefold(), (condense(row["places"]), row["when"]))
        if section == "Dinosaurs":
            where, when = "Prehistoric Caverns, deep underground", ""
        notes = []
        if title.casefold() in young_of:
            notes.append("Has young")
        if title.casefold() in jars:
            notes.append("Can be caught in a jar")
        rows.append([section, title, where, when[:1].upper() + when[1:], "; ".join(notes)])
    # species only the in-game journals name; three of them are group names, listed above one by one
    have = {r[1].casefold() for r in rows} | {"hummingbird", "lizard", "mouse"}
    for name, (where, when) in known.items():
        if name not in have:
            section = "Birds" if "toucan" in name else "Insects, spiders and small creatures"
            rows.append([section, title_of[name], where, when, "Can be caught in a jar" if name in jars else ""])
    print("  not on the server any more:", skipped)
    rows.sort(key=lambda r: (r[0], r[1].casefold()))
    write("creatures.csv", ["Section", "Name", "Where", "When", "Notes"], rows)


# ---------------------------------------------------------------- pets, fish, cooking, recipes
def pets(plugins: Path) -> None:
    market = {"Baby Cassowary", "Sleepy the Otter"}
    homes = {"Husk": "deserts and oases, in the open", "Spider": "dark places in the Overworld",
             "Piglin Brute": "bastions", "Wither Skeleton": "Nether fortresses"}
    left_out = []
    laurels: dict[str, int] = {}
    for page in load(plugins / "EulogiaGuiOverlays/laurels.yml")["pages"]:
        for item in page["items"]:
            if "pet" in item:
                laurels[clean(item["short-name"])] = item["price"]
    rows = []
    for path in sorted((plugins / "MCPets/Pets").rglob("*.yml")):
        icon = load(path).get("Icon") or {}
        name = clean(icon.get("Name"))
        if not name:
            continue
        text = [clean(x) for x in icon.get("Description") or []]
        role = text.pop(0) if text and text[0] in {"Helper", "Fighter", "Booster"} else ""
        source = f"Laurel shop, {laurels[name]:,} Laurels" if name in laurels else "The Market, $25,000" if name in market else ""
        for mob, home in homes.items():
            if name in (f"Elite {mob}", f"Elite Baby {mob}"):
                text = text or ["Follows you around."]
                source = f"Rare drop from the {name} ({home})"
        if not source:  # only staff can give it out: not on the wiki (owner, 31 Dec 2026)
            left_out.append(name)
            continue
        group = "Cubees" if "Cubee" in name else "Elites" if name.startswith("Elite") else "Friends"
        rows.append([group, name, role, " ".join(text), source])
    print("  only from staff, left out:", left_out)
    write("pets.csv", ["Group", "Name", "Role", "What it does", "Where to get it"], rows)


def fish(plugins: Path) -> None:
    items = load(plugins / "CustomFishing/contents/item/default.yml")
    games = {"timing": "Easy", "hold": "Medium", "tension": "Hard"}
    waters: dict[str, set[str]] = defaultdict(set)
    label = {"cold_ocean": "Oceans", "deep_frozen_ocean": "Oceans", "frozen_ocean": "Oceans", "lukewarm_ocean": "Oceans",
             "ocean": "Oceans", "deep_cold_ocean": "Deep oceans", "deep_lukewarm_ocean": "Deep oceans",
             "deep_ocean": "Deep oceans", "warm_ocean": "Warm oceans"}

    def walk(node: object) -> None:
        if not isinstance(node, dict):
            return
        biomes = (node.get("conditions") or {}).get("biome") if isinstance(node.get("conditions"), dict) else None
        if biomes:
            for line in node.get("list") or []:
                key, _, amount = str(line).partition(":")
                if amount.startswith("+"):
                    for biome in biomes:
                        short = biome.split(":")[-1]
                        waters[key].add(label.get(short, short.replace("_", " ").capitalize() + "s"))
        for child in node.values():
            walk(child)

    walk(load(plugins / "CustomFishing/loot-conditions.yml"))
    rows = []
    for key, body in items.items():
        if key == "vanilla" or not body.get("nick") or not body.get("size"):
            continue
        low, high = str(body["size"]).split("~")
        rows.append([clean(body["nick"]), ", ".join(sorted(waters[key])) or "Any water", f"{low} to {high} cm",
                     body.get("score", ""), games.get((body.get("group") or [""])[0], "")])
    write("fish.csv", ["Name", "Where", "Size", "Contest points", "Minigame"], rows)


def cooking(plugins: Path, names: Names) -> None:
    grouped: dict[tuple[str, str], dict] = {}
    for path in sorted((plugins / "EmakiCooking/recipes").rglob("*.yml")):
        data = load(path)
        station = path.parent.name.replace("_", " ").capitalize()
        name = clean(data["display_name"])
        level = max([int(x) for x in re.findall(r"ecoskills_cooking% >= (\d+)", json.dumps(data.get("availability_condition") or {}))] or [0])
        slots = data.get("ingredients") or data.get("inputs") or [data["input"]]
        used: Counter[str] = Counter()
        for slot in slots:
            used[" or ".join(dict.fromkeys(names.get(s) for s in slot["item_sources"]))] += int(slot.get("amount") or 1)
        for extra in data.get("container", {}).get("item_sources", [])[:1]:
            used[names.get(extra)] += 1
        entry = grouped.setdefault((station, name), {"level": level, "variants": []})
        entry["level"] = min(entry["level"], level)
        entry["variants"].append(used)
    rows = []
    for (station, name), entry in grouped.items():
        variants = entry["variants"]
        common = set(variants[0].items()).intersection(*(set(v.items()) for v in variants))
        parts = [f"{n} × {i}" if n > 1 else i for i, n in variants[0].items() if (i, n) in common]
        if len(variants) > 1:
            rest = [sorted(f"{n} × {i}" if n > 1 else i for i, n in v.items() if (i, n) not in common) for v in variants]
            width = max(map(len, rest))
            if width == 0:
                pass  # the variants only differ in how the station is used
            elif width == 1:
                parts.append("one of: " + ", ".join(sorted({r[0] for r in rest if r})))
            else:
                parts.append(f"{width} more, from: " + ", ".join(sorted({x for r in rest for x in r})))
        rows.append([station, name, entry["level"], " + ".join(parts)])
    rows.sort(key=lambda r: (r[0], r[2], r[1]))
    write("cooking.csv", ["Station", "Dish", "Cooking level", "Ingredients"], rows)


def recipes(plugins: Path, names: Names) -> None:
    stations = {"crafting_table": "Crafting table", "smithing_table": "Smithing table", "furnace": "Furnace",
                "blast_furnace": "Blast furnace", "smoker": "Smoker", "campfire": "Campfire"}
    merged: dict[tuple, dict] = {}
    hidden = []
    for path in sorted((plugins / "EcoCrafting/recipes").rglob("*.yml")):
        data = load(path)
        if not data.get("enabled", True):
            continue
        # a recipe the game itself hides until it is learnt stays off the wiki
        if data.get("visibility-conditions") or (data.get("locked-by-default") and not data.get("show-when-locked")):
            hidden.append(path.stem)
            continue
        kind = data["type"]
        if "output" not in data:
            print("  no output, left out:", path.stem)
            continue
        raw = str(data["output"]).split()
        result = names.get(raw[0])
        amount = int(raw[1]) if len(raw) > 1 and raw[1].isdigit() else 1
        if kind == "crafting_table":
            used: Counter[str] = Counter()
            for cell in data["recipe"]:
                if cell:
                    bits = str(cell).split()
                    many = int(bits[1]) if len(bits) > 1 and bits[1].isdigit() else 1
                    used[names.get(bits[0])] += many
            text = " + ".join(f"{n} × {i}" if n > 1 else i for i, n in used.items())
        elif kind == "smithing_table":
            text = " + ".join(names.get(data[k]) for k in ("template", "base", "addition") if data.get(k))
        else:
            text = names.get(data["input"])
        note = clean(" ".join(data.get("locked-lore") or []))
        key = (data["category"], result, amount, text, note)
        merged.setdefault(key, {"stations": []})["stations"].append(stations[kind])
    rows = [[c.capitalize(), r if n == 1 else f"{r} × {n}", ", ".join(dict.fromkeys(v["stations"])), t, note]
            for (c, r, n, t, note), v in merged.items()]
    rows.sort(key=lambda r: (r[0], r[1].casefold(), r[3]))
    write("recipes.csv", ["Category", "Result", "Station", "Ingredients", "Unlocks"], rows)
    print("  hidden in game, left out:", len(hidden), hidden[:12])


# ---------------------------------------------------------------- skills and collections
def skills(plugins: Path) -> None:
    base = plugins / "EcoSkills"
    effects = {p.stem: load(p) for p in (base / "effects").glob("*.yml")}
    stats = {p.stem: re.sub(r"^\W+", "", clean(load(p)["name"])) for p in (base / "stats").glob("*.yml") if p.stem[0] != "_"}
    rows, perks = [], []
    for path in sorted((base / "skills").glob("[!_]*.yml")):
        data = load(path)
        keys = re.findall(r"%ecoskills_(\w+?)_name%", " ".join(data["gui"]["lore"]))
        own = [k for k in keys if k in effects]
        rows.append([clean(data["name"]), clean(data["description"]), ", ".join(stats[k] for k in keys if k in stats),
                     ", ".join(clean(effects[k]["name"]) for k in own)])
    write("skills.csv", ["Skill", "How to level it", "Stats", "Perks"], rows)


def collections(plugins: Path) -> None:
    base = plugins / "EcoCollections"
    groups = {p.stem: clean(load(p)["name"]) for p in (base / "groups").glob("[!_]*.yml")}
    rows = []
    for path in sorted((base / "collections").rglob("*.yml")):
        if path.stem[0] == "_":
            continue
        data = load(path)
        if data["group"] == "acc_secrets":
            continue
        text = clean((data.get("description") or [""])[0])
        if text.endswith(","):
            text = clean(" ".join(data["description"][:2]))
        rows.append([groups[data["group"]], clean(data["name"]), text, len(data["tier-requirements"]), data["tier-requirements"][-1]])
    rows.sort(key=lambda r: (r[0], r[1].casefold()))
    write("collections.csv", ["Group", "Collection", "Goal", "Tiers", "Last tier at"], rows)


def main() -> None:
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    plugins, finds, listing = map(Path, sys.argv[1:4])
    wanted = sys.argv[4:] or ["enchantments", "creatures", "pets", "fish", "cooking", "recipes", "skills", "collections"]
    names = Names(plugins) if {"cooking", "recipes"} & set(wanted) else None
    jobs = {"enchantments": lambda: enchantments(plugins), "creatures": lambda: creatures(plugins, finds, listing),
            "pets": lambda: pets(plugins), "fish": lambda: fish(plugins), "cooking": lambda: cooking(plugins, names),
            "recipes": lambda: recipes(plugins, names), "skills": lambda: skills(plugins),
            "collections": lambda: collections(plugins)}
    for part in wanted:
        jobs[part]()
    if names:
        print("names guessed from ids:", dict(names.unknown))


if __name__ == "__main__":
    main()
