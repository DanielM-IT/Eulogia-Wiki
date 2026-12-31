"""Colour and pictures for every page. MkDocs runs this at build time (see `hooks` in mkdocs.yml).

- Each page gets a coloured banner with an icon and a few pictures.
- A table row whose first cell is a bold name gets the picture of that name from docs/assets/pics,
  or the icon listed in ICONS. The pages themselves stay plain text.
The enchantment pages only get the banner: their tables have their own item icons.
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path

PICS = Path(__file__).resolve().parents[1] / "docs" / "assets" / "pics"
HAVE = {p.stem for p in PICS.glob("*.webp")}

SECTIONS = {"start": "start", "adventure": "adventure", "skills": "skills", "economy": "economy", "enchantments": "enchant",
            "mechanics": "enchant", "catalogues": "lists", "commands": "commands"}

# page: (icon, pictures for the banner)
PAGES = {
    "start/index": ("compass", "creatures_deer creatures_robin pets_plains-cubee"),
    "start/world": ("earth", "creatures_lion creatures_reindeer creatures_penguin"),
    "start/claims": ("fence", "items_oak-planks creatures_otter pets_grass-cubee"),
    "start/travel": ("map-marker-path", "creatures_bald-eagle creatures_pelican"),
    "start/death": ("heart-pulse", "items_medical-kit items_bandage pets_skeleton-cubee"),
    "start/seasons": ("weather-partly-snowy-rainy", "pets_snow-cubee creatures_peacock pets_desert-cubee"),
    "start/screen": ("monitor-dashboard", "pets_good-cubee"),
    "adventure/classes": ("sword-cross", "items_glacial-edge items_titan-hammer items_verdant-longbow"),
    "adventure/gear": ("shield-sword", "items_angels-grace-greatsword items_ruby-axe items_enderite-bow"),
    "adventure/parties": ("account-group", "pets_elite-husk pets_elite-wither-skeleton pets_elite-piglin-brute"),
    "adventure/dungeons": ("gate", "bosses_minotaur bosses_zahar pets_elite-spider"),
    "adventure/monsters": ("skull", "pets_elite-wither-skeleton pets_elite-husk pets_elite-spider"),
    "adventure/places": ("map-search", "bosses_tortus creatures_tyrannosaurus-rex bosses_sun-pharaoh"),
    "skills/skills": ("star-shooting", "pets_lush-cubee items_enderite-pickaxe items_ruby-axe"),
    "skills/farming": ("sprout", "creatures_honey-bee creatures_robin pets_mushroom-cubee"),
    "skills/cooking": ("pot-steam", "items_wok items_oven items_chopping-board"),
    "skills/fishing": ("fish", "creatures_rainbow-fish creatures_mahi-mahi creatures_orange-koi"),
    "skills/wildlife": ("paw", "creatures_giraffe creatures_snowy-owl creatures_orca"),
    "skills/pets": ("dog-side", "pets_lush-cubee pets_sleepy-the-otter pets_jungle-cubee"),
    "skills/crafting": ("hammer-wrench", "items_enderite-pickaxe items_angels-grace-pickaxe items_ruby"),
    "skills/ships": ("sail-boat", "creatures_seagull bosses_kraken creatures_orca"),
    "economy/professions": ("briefcase", "items_enderite-pickaxe items_ruby-axe creatures_honey-bee"),
    "economy/trading": ("store", "pets_sleepy-the-otter pets_baby-cassowary"),
    "economy/quests": ("script-text", "pets_mole creatures_raven"),
    "economy/battle-pass": ("trophy", "pets_baby-cassowary items_ruby-sword"),
    "economy/collections": ("book-open-page-variant", "creatures_peacock creatures_triceratops creatures_lionfish"),
    "economy/events": ("party-popper", "creatures_penguin creatures_reindeer pets_snow-cubee"),
    "mechanics/index": ("auto-fix", ""),
    "mechanics/five-enchant-limit": ("numeric-5-circle", ""),
    "mechanics/conflicts": ("close-octagon", ""),
    "mechanics/prerequisites": ("link-variant", ""),
    "mechanics/enchanted-books": ("book-open-variant", ""),
    "catalogues/index": ("format-list-bulleted", "creatures_peacock bosses_skog pets_lush-cubee"),
    "catalogues/creatures": ("paw", "creatures_giraffe creatures_peacock creatures_whale-shark creatures_triceratops"),
    "catalogues/bosses": ("skull-crossbones", "bosses_void-sovereign bosses_kraken bosses_minotaur"),
    "catalogues/pets": ("dog-side", "pets_lush-cubee pets_sleepy-the-otter pets_elite-husk"),
    "catalogues/fish": ("fish", "creatures_rainbow-fish creatures_orange-koi creatures_piranha"),
    "catalogues/cooking": ("pot-steam", "items_wok items_oven items_juicer"),
    "catalogues/recipes": ("hammer-wrench", "items_angels-grace-greatsword items_ruby-sword items_enderite-axe"),
    "catalogues/skills": ("star-shooting", "pets_lush-cubee"),
    "catalogues/collections": ("book-open-page-variant", "creatures_triceratops creatures_lionfish"),
    "commands/index": ("console", ""),
}

# names without a picture of their own
ICONS = {
    # classes
    "Warrior": "axe-battle", "Guardian": "shield", "Cleric": "hand-heart", "Ranger": "bow-arrow", "Assassin": "knife", "Mage": "wizard-hat",
    # professions
    "Miner": "pickaxe", "Lumberjack": "axe", "Farmer": "barley", "Fisherman": "fish", "Hunter": "paw", "Slayer": "skull", "Builder": "wall",
    "Breeder": "egg", "Beekeeper": "bee", "Trainer": "dog-side", "Smelter": "fire", "Enchanter": "auto-fix", "Toolsmith": "hammer",
    "Armorer": "tshirt-crew", "First": "numeric-1-circle", "Second": "numeric-2-circle", "Third": "numeric-3-circle", "Fourth": "numeric-4-circle",
    # skills
    "Combat": "sword-cross", "Archery": "bow-arrow", "Defense": "shield", "Stealth": "incognito", "Mining": "pickaxe", "Woodcutting": "axe",
    "Farming": "barley", "Fishing": "fish", "Cooking": "pot-steam", "Building": "wall", "Exploration": "compass", "Herbalism": "leaf",
    "Alchemy": "flask", "Enchanting": "auto-fix", "Smithing": "anvil", "Digging": "shovel", "Taming": "paw", "Hunting": "target",
    "Beekeeping": "bee", "Archaeology": "bone", "Carpentry": "hand-saw", "Trading": "handshake", "Sailing": "sail-boat", "Acrobatics": "run-fast",
    "Agility": "run-fast", "Husbandry": "cow", "Medicine": "medical-bag", "Crafting": "hammer-wrench", "Jewelry": "diamond-stone",
    "Jewellery": "diamond-stone", "Riding": "horse", "Swimming": "swim", "Excavation": "shovel", "Forging": "anvil", "Endurance": "heart",
    "Dungeoneering": "gate", "Animal Husbandry": "cow", "Metalworking": "anvil", "Trade": "handshake", "Sculk": "skull",
    "Archaeologist": "bone", "Sapphire": "diamond-stone", "Moonstone": "moon-waning-crescent", "Carpenter's Table": "hand-saw", "Recycling Table": "recycle",
    # dungeons
    "The Crimson Pagoda": "fire", "The Wild Pit": "pig-variant", "The Temple of Trials": "puzzle", "The North Pole": "snowflake",
    "Ashen Catacombs": "coffin", "The Forgotten City": "city-variant", "The Berserker's Den": "axe-battle", "The Drowned Colosseum": "waves",
    "The Shattered Crown": "crown", "The Tomb of the Sand Kings": "pyramid", "The Heart of the Canopy": "tree", "Cinderhold": "castle",
    "The Brimstone Foundry": "volcano",
    # places
    "Great strongholds": "castle", "Desert temples": "pyramid", "Volcanoes on land": "volcano", "Volcano islands": "island",
    "Pirate islands": "pirate", "Knights' castles": "castle", "Dark cathedrals": "church", "World arenas": "stadium",
    "Prehistoric Caverns": "bone", "Sewers": "pipe", "Mining Camps and Mines": "pickaxe", "Dig sites and Fossil Quarries": "shovel",
    "Goblin camps and giant ruins": "tent", "Medieval Forts": "chess-rook", "Pillager camps and watchtowers": "tower-fire",
    "Badlands Warrior Tombs": "coffin", "Farmers' Oases, Fishers' Rests and Crumbling Outposts": "palm-tree", "Pale Oak Mansion": "home-city",
    # events
    "Fishing Contest": "fish", "Christmas": "pine-tree", "Snowball Fight": "snowflake", "Valentine": "heart", "Harvest Fair": "corn",
    "Egg Hunt": "egg-easter", "Team races": "flag-checkered", "Build contests": "wall", "Treasure hunts": "treasure-chest",
    # travel, claims, world
    "Home I": "home", "Home II": "home-plus", "Nether Home": "fire", "End Home": "weather-night", "North": "compass", "South": "sword-cross",
    "At the start": "flag", "Land Tier I": "land-plots", "Land Tier II": "land-plots", "Nether Claim I / II": "fire", "End Claim I / II": "weather-night",
    # market and trading
    "Ender chest row 4 / row 5": "treasure-chest", "Shulker boxes anywhere": "package-variant", "Portable crafting table": "grid",
    "Portable Carpenter's Table": "hand-saw", "4th profession slot": "briefcase-plus", "Elytra slot": "feather", "More claims": "land-plots",
    "Deep Pockets I book": "bag-personal", "XP Flask": "flask", "Merge Books": "book-multiple", "Auction house": "gavel",
    "Chest shop": "treasure-chest", "Buy orders": "clipboard-list", "Trade": "handshake", "Pay": "cash",
    # quests and rewards
    "Welcome tour": "map-marker-path", "Bounty": "target", "Item target": "package-variant", "Big order": "truck", "Battle Pass quests": "trophy",
    "Daily reward": "gift", "Daily": "calendar-today", "Weekly": "calendar-week", "The Champion": "trophy", "The Market": "store",
    "Elite monsters": "skull",
    # stations
    "Work Table": "table-furniture", "Stonecutter": "saw-blade", "Cooking stations": "pot-steam",
    # the catalogue overview
    "Creatures": "paw", "Bosses": "skull-crossbones", "Pets": "dog-side", "Fish": "fish", "Cooking recipes": "pot-steam",
    "Crafting recipes": "hammer-wrench", "Skills": "star-shooting", "Collections": "book-open-page-variant", "Enchantments": "auto-fix",
}

# names that borrow another picture
SAME = {"Carnivoret": "items_carnivoret-helmet", "Valentine": "items_valentine-helmet", "Angels Grace": "items_angels-grace-helmet",
        "Pharaoh": "bosses_sun-pharaoh", "Seraphite": "items_seraphite-ingot", "Silver": "items_silver-ingot",
        "Crystal ores": "items_blue-crystal", "Enderite": "items_enderite-sword", "Dual Daggers": "items_dual-daggers"}


# rows that have no picture yet get this icon, so a list has no gaps
FILL = {"catalogues/creatures": "paw", "catalogues/bosses": "skull-crossbones", "catalogues/recipes": "cube-outline"}

# the collection list: an icon for each group
GROUPS = {"Challenges": "medal", "Exploration": "compass", "Naturalist": "leaf", "Professions": "briefcase", "Structures": "castle",
          "Bosses": "skull-crossbones", "Combat": "sword-cross", "Farming": "barley", "Foraging": "axe", "Hunting": "paw", "Mining": "pickaxe",
          "Fishing": "fish", "Cooking": "pot-steam", "Wildlife": "paw", "Dungeon": "gate"}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def picture(name: str, page: str) -> str | None:
    kinds = {"catalogues/creatures": ["creatures"], "catalogues/pets": ["pets"], "catalogues/bosses": ["bosses"],
             "catalogues/fish": ["items", "creatures"]}.get(page, ["items", "bosses"])
    if page in ("economy/events", "catalogues/collections"):
        return None
    for key in [f"{k}_{slug(name)}" for k in kinds] + [SAME.get(name, "")]:
        if key in HAVE:
            return key
    return None


def on_page_markdown(markdown: str, page, config, files) -> str:
    key = page.file.src_uri[:-3]
    if key == "index":
        section, icon, pics = "home", "", ""
    else:
        section = "adventure" if key == "catalogues/bosses" else SECTIONS.get(key.split("/")[0], "home")
        icon, pics = PAGES.get(key, ("auto-fix", ""))
    up = posixpath.relpath("assets/pics", posixpath.dirname(page.file.src_uri) or ".")

    def img(name: str, css: str, alt: str = "") -> str:
        return f"![{alt}]({up}/{name}.webp){{ .{css} loading=lazy }}"

    if section != "enchant" and section != "home":
        def row(match: re.Match) -> str:
            name = re.sub(r" × \d+$", "", match[1]).rstrip(":").replace("\\|", "|")
            pic = picture(name, key)
            if pic:
                size = "pic-boss" if pic.startswith("bosses_") else "pic-item" if pic.startswith("items_") else "pic-mob"
                return f"| {img(pic, 'pic .' + size, name)}&nbsp;**{match[1]}**"
            if name in ICONS and key != "catalogues/collections":
                return f"| :material-{ICONS[name]}:{{ .row-icon }}&nbsp;**{match[1]}**"
            if key in FILL:
                return f"| :material-{FILL[key]}:{{ .row-icon .row-big }}&nbsp;**{match[1]}**"
            if key == "catalogues/collections":
                return f"| :material-{group}:{{ .row-icon }}&nbsp;**{match[1]}**"
            return match[0]

        parts = re.split(r"(?m)^(?=## )", markdown)
        for i, part in enumerate(parts):
            head = part.split("\n", 1)[0]
            group = next((icon_ for word, icon_ in GROUPS.items() if word in head), "star")
            parts[i] = re.sub(r"^\| \*\*([^*\n]+)\*\*", row, part, flags=re.M)
        markdown = "".join(parts)

    title = re.match(r"\s*# (.+)\n", markdown)
    if title and icon:
        shown = " ".join(img(p, "hero-pic") for p in pics.split() if p in HAVE)
        hero = f'<div class="hero s-{section}" markdown>\n\n# :material-{icon}:{{ .hero-icon }} {title[1]}\n\n'
        if shown:
            hero += f'<p class="hero-pics" markdown>{shown}</p>\n\n'
        markdown = hero + "</div>\n" + markdown[title.end():]
        page.meta.setdefault("title", title[1])
    return markdown
