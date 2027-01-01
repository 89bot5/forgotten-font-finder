"""Rebuild site/fonts.json.

Usage: python scripts/build.py GOOGLE_FONTS_DIR ANALYTICS_DIR

GOOGLE_FONTS_DIR  checkout of github.com/google/fonts (dates, licences, tags)
ANALYTICS_DIR     checkout of github.com/radames/google-fonts-analytics-archive
"""
import collections
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

fonts_dir, stats_dir = Path(sys.argv[1]), Path(sys.argv[2])
OUT = Path(__file__).resolve().parent.parent / "site" / "fonts.json"

# Legibility: 2 = good for paragraphs, 1 = headlines, 0 = hard to read.
# Style tags that make a font hard to read:
HARD = {
    "/Theme/Blackletter", "/Theme/Distressed", "/Theme/Wacky", "/Theme/Shaded",
    "/Theme/Inline", "/Theme/Blobby", "/Theme/Pixel", "/Theme/Stencil",
    "/Theme/Tuscan", "/Theme/Medieval", "/Script/Formal", "/Serif/Fat Face",
}
SPECIAL = {"/Special use/Barcode", "/Special use/Redaction", "/Special use/Symbols"}
NOT_TEXT = re.compile(r"Barcode|Blank|Redacted|Flow |Emoji|Icons|Symbols")

# Corrections made by eye, where the tags get it wrong. Edit these freely.
READABLE = {
    "Tuffy",
    "Oldenburg",
    "Linden Hill",
    "Lancelot",
    "Gideon Roman",
    "Simonetta",
    "Jacques Francois",
    "Port Lligat Slab",
    "Port Lligat Sans",
    "Junge",
    "Buda",
    "Averia Gruesa Libre",
    "Averia Sans Libre",
    "Tauri",
    "Gafata",
    "Delius Swash Caps",
    "Rosarivo",
    "Prociono",
    "Alike Angular",
    "Della Respira",
    "Fresca",
    "Baumans",
    "Nova Round",
    "Nova Flat",
    "Nova Oval",
    "Nova Cut",
    "Nova Slim",
    "Salsa",
    "Happy Monkey",
    "Kelly Slab",
    "Expletus Sans",
    "Overlock SC",
    "Elsie",
}
HARD_TO_READ = {
    "Montserrat Underline",
    "Puppies Play",
    "Kolker Brush",
    "Sassy Frass",
    "Flavors",
    "Geostar Fill",
    "Londrina Outline",
    "Stalinist One",
    "Dorsa",
    "Tulpen One",
    "Waterfall",
    "Licorice",
    "Ruthie",
    "Ribeye Marrow",
    "Dr Sugiyama",
    "Bilbo",
    "Bilbo Swash Caps",
    "Fascinate",
    "Atomic Age",
    "Diplomata SC",
    "Wire One",
}


def load_repo():
    """Licence and earliest copyright year for each family."""
    repo = {}
    for path in fonts_dir.glob("*/*/METADATA.pb"):
        text = path.read_text(encoding="utf-8")
        name = re.search(r'^name: "(.*?)"', text, re.M).group(1)
        notices = re.findall(r'copyright: "(.*)"', text)
        years = [int(y) for n in notices
                 for y in re.findall(r"\b(19[89]\d|20[0-2]\d)\b", n)]
        licence = re.search(r'license: "(.*?)"', text).group(1)
        repo[name] = (licence, min(years, default=None))
    return repo


def load_tags():
    tags = collections.defaultdict(set)
    with open(fonts_dir / "tags/all/families.csv", encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) == 4 and not row[1] and float(row[3]) >= 40:
                tags[row[0]].add(row[2])
    return tags


def legibility(family, tags):
    name, kinds = family["family"], family.get("classifications") or []
    if name in READABLE:
        return 2
    if name in HARD_TO_READ or tags & HARD:
        return 0
    plain = family["category"] in ("Serif", "Sans Serif", "Monospace")
    return 2 if plain and not {"Display", "Handwriting"} & set(kinds) else 1


def main():
    families = json.loads((stats_dir / "fonts.json").read_text())["familyMetadataList"]
    views = {s["family"]: s["viewsByDateRange"]["year"]["views"]
             for s in json.loads((stats_dir / "stats.json").read_text())}
    repo, tags = load_repo(), load_tags()

    rows = []
    for fam in families:
        name = fam["family"]
        if name not in views or name not in repo:
            continue
        if "latin" not in fam["subsets"] or fam.get("primaryScript") not in (None, "", "Latn"):
            continue
        if (tags[name] & SPECIAL or NOT_TEXT.search(name)
                or "Symbols" in (fam.get("classifications") or [])):
            continue
        licence, year = repo[name]
        added = fam["dateAdded"]
        if year is not None and year >= int(added[:4]):
            year = None  # only kept when it is older than the date added
        styles = list(fam["fonts"])
        rows.append([
            name, ", ".join(fam["designers"]), fam["category"], licence, added, year,
            views[name], 0, legibility(fam, tags[name]), len(styles),
            "400" if "400" in styles else styles[0],
        ])

    rows.sort(key=lambda r: -r[6])
    for rank, row in enumerate(rows, 1):  # 1 = most used
        row[7] = rank

    # Stop rather than publish a broken list if a source changes shape.
    top = [r[0] for r in rows[:20]]
    if len(rows) < 1000 or "Roboto" not in top:
        sys.exit(f"Data looks wrong: {len(rows)} fonts, top 20 {top}")

    as_of = subprocess.check_output(
        ["git", "-C", str(stats_dir), "log", "-1", "--format=%cs", "--", "stats.json"],
        text=True).strip()
    lines = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    OUT.write_text(f'{{"asOf":"{as_of}","fonts":[\n{lines}\n]}}\n', encoding="utf-8")
    print(f"{len(rows)} fonts, usage as of {as_of}")


main()
