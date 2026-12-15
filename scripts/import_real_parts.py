"""Build a compact seed from docyx/pc-part-dataset (MIT); prices are estimates."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://raw.githubusercontent.com/docyx/pc-part-dataset/c52a04ca9465c83997ed335f7767b09a2005dd26/data/json/"
KINDS = {"cpu": "cpu", "motherboard": "motherboard", "memory": "memory", "video-card": "gpu", "power-supply": "psu", "cpu-cooler": "cooler", "case": "case"}
PRICES = {"cpu": 25000, "motherboard": 18000, "memory": 8000, "gpu": 50000, "psu": 9000, "cooler": 3000, "case": 8000, "storage": 7000, "hdd": 6000}


def fetch(kind):
    with urlopen(Request(BASE + kind + ".json", headers={"User-Agent": "PC-Compatibility-Engine"}), timeout=30) as response:
        return json.load(response)


def convert(row, category):
    name = row.get("name")
    if not name or not isinstance(name, str):
        return None
    # Do not convert the source's USD prices to roubles: use existing category estimates.
    item = {"id": "pcparts-" + category + "-" + hashlib.sha256(name.casefold().encode()).hexdigest()[:16], "name": name, "category": category, "price": PRICES[category]}
    specs = {}
    if category == "cpu":
        item.update(cores=row.get("core_count"), tdp=row.get("tdp"))
        specs.update(boost_ghz=row.get("boost_clock"))
    elif category == "motherboard":
        item.update(socket=row.get("socket"), form_factor=row.get("form_factor"))
        specs.update(ram_slots=row.get("memory_slots"), ram_max_gb=row.get("max_memory"))
    elif category == "memory":
        speed, modules = row.get("speed"), row.get("modules")
        if isinstance(speed, list) and len(speed) == 2:
            item["memory_type"] = "DDR" + str(speed[0])
            specs["speed_mtps"] = speed[1]
        if isinstance(modules, list) and len(modules) == 2:
            specs["capacity_gb"] = modules[0] * modules[1]
    elif category == "gpu":
        item["length_mm"] = row.get("length")
        specs.update(vram_gb=row.get("memory"), chipset=row.get("chipset"))
    elif category == "psu":
        item["wattage"] = row.get("wattage")
        specs.update(efficiency=row.get("efficiency"), modular=row.get("modular"))
    elif category in ("storage", "hdd"):
        specs.update(capacity_gb=row.get("capacity"), interface=row.get("interface"))
        form = str(row.get("form_factor") or "")
        if form.startswith("M.2"):
            item["storage_kind"] = "M.2"
        elif "2.5" in form:
            item["storage_kind"] = "2.5"
    elif category == "case":
        item["drive_bays_35"] = row.get("internal_35_bays")
    item["specifications"] = {key: value for key, value in specs.items() if value is not None}
    return item


def main():
    result = {category: [] for category in PRICES}
    sources = [(kind, category) for kind, category in KINDS.items()] + [("internal-hard-drive", "storage"), ("internal-hard-drive", "hdd")]
    cache = {}
    for kind, category in sources:
        if kind not in cache:
            cache[kind] = fetch(kind)
        seen = set()
        for row in cache[kind]:
            if kind == "internal-hard-drive":
                drive_type = str(row.get("type", "")).upper()
                if category == "storage" and drive_type != "SSD":
                    continue
                if category == "hdd" and not (drive_type.isdigit() or drive_type == "HDD"):
                    continue
            item = convert(row, category)
            if item is None or item["name"].casefold() in seen:
                continue
            seen.add(item["name"].casefold())
            result[category].append(item)
            if len(result[category]) == 120:
                break
    destination = Path(__file__).resolve().parent.parent / "app" / "real_parts.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print({category: len(items) for category, items in result.items()})


if __name__ == "__main__":
    main()
