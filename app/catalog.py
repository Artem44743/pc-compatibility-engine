import os
import json
import sqlite3
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["cpu", "motherboard", "memory", "gpu", "psu", "cooler", "storage", "hdd", "case"]
Tier = Literal["budget", "standard", "premium"]


class Component(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    category: Category
    price: int
    tier: Tier = "standard"
    socket: str | None = None
    memory_type: str | None = None
    wattage: int | None = None
    tdp: int | None = None
    form_factor: str | None = None
    supported_sockets: list[str] = Field(default_factory=list)
    length_mm: float | None = None
    height_mm: int | None = None
    max_gpu_length_mm: int | None = None
    max_cooler_height_mm: int | None = None
    supported_form_factors: list[str] = Field(default_factory=list)
    storage_kind: str | None = None
    m2_slots: int | None = None
    drive_bays_35: int | None = None
    drive_bays_25: int | None = None
    release_year: int | None = None
    cores: int | None = None
    threads: int | None = None
    boost: float | None = None
    supported_chipsets: list[str] | None = None
    performance_tier: str | None = None
    image: str | None = None
    specifications: dict[str, Any] = Field(default_factory=dict)


SEED_COMPONENTS = [
    Component(
        id="cpu-i5-14600k",
        name="Intel Core i5-14600K",
        category="cpu",
        price=34999,
        socket="LGA1700",
        tdp=181,
    ),
    Component(
        id="cpu-i5-12400f",
        name="Intel Core i5-12400F",
        category="cpu",
        price=15999,
        socket="LGA1700",
        tdp=117,
    ),
    Component(
        id="cpu-i7-14700k",
        name="Intel Core i7-14700K",
        category="cpu",
        price=47999,
        socket="LGA1700",
        tdp=253,
    ),
    Component(
        id="cpu-r7-7800x3d",
        name="AMD Ryzen 7 7800X3D",
        category="cpu",
        price=42999,
        socket="AM5",
        tdp=120,
    ),
    Component(
        id="cpu-r5-7600",
        name="AMD Ryzen 5 7600",
        category="cpu",
        price=19999,
        socket="AM5",
        tdp=88,
    ),
    Component(
        id="cpu-r7-5800x",
        name="AMD Ryzen 7 5800X",
        category="cpu",
        price=22999,
        socket="AM4",
        tdp=105,
    ),
    Component(
        id="cpu-i3-12100f",
        name="Intel Core i3-12100F",
        category="cpu",
        price=8999,
        tier="budget",
        socket="LGA1700",
        tdp=89,
    ),
    Component(
        id="cpu-i3-10100f",
        name="Intel Core i3-10100F",
        category="cpu",
        price=5999,
        tier="budget",
        socket="LGA1200",
        tdp=65,
    ),
    Component(
        id="cpu-r5-5500",
        name="AMD Ryzen 5 5500",
        category="cpu",
        price=9999,
        tier="budget",
        socket="AM4",
        tdp=65,
    ),
    Component(
        id="cpu-r5-4500",
        name="AMD Ryzen 5 4500",
        category="cpu",
        price=7999,
        tier="budget",
        socket="AM4",
        tdp=65,
    ),
    Component(
        id="mb-b760-plus",
        name="ASUS TUF Gaming B760-PLUS WIFI",
        category="motherboard",
        price=21999,
        socket="LGA1700",
        memory_type="DDR5",
        form_factor="ATX",
    ),
    Component(
        id="mb-b660m-d4",
        name="MSI PRO B660M-A DDR4",
        category="motherboard",
        price=14999,
        socket="LGA1700",
        memory_type="DDR4",
        form_factor="Micro-ATX",
    ),
    Component(
        id="mb-x670-p",
        name="ASRock X670E PG Lightning",
        category="motherboard",
        price=29999,
        socket="AM5",
        memory_type="DDR5",
        form_factor="ATX",
    ),
    Component(
        id="mb-b550-plus",
        name="ASUS TUF Gaming B550-PLUS",
        category="motherboard",
        price=13999,
        socket="AM4",
        memory_type="DDR4",
        form_factor="ATX",
    ),
    Component(
        id="mb-h610m-d4",
        name="ASRock H610M-HDV/M.2 DDR4",
        category="motherboard",
        price=7499,
        tier="budget",
        socket="LGA1700",
        memory_type="DDR4",
        form_factor="Micro-ATX",
    ),
    Component(
        id="mb-h510m",
        name="Gigabyte H510M H",
        category="motherboard",
        price=6499,
        tier="budget",
        socket="LGA1200",
        memory_type="DDR4",
        form_factor="Micro-ATX",
    ),
    Component(
        id="mb-a520m",
        name="MSI A520M-A PRO",
        category="motherboard",
        price=6999,
        tier="budget",
        socket="AM4",
        memory_type="DDR4",
        form_factor="Micro-ATX",
    ),
    Component(
        id="mb-b650-tomahawk",
        name="MSI MAG B650 TOMAHAWK WIFI",
        category="motherboard",
        price=23999,
        socket="AM5",
        memory_type="DDR5",
        form_factor="ATX",
    ),
    Component(
        id="ram-ddr5-32",
        name="Corsair Vengeance 32 GB DDR5",
        category="memory",
        price=10999,
        memory_type="DDR5",
    ),
    Component(
        id="ram-ddr4-32",
        name="Kingston Fury Beast 32 GB DDR4",
        category="memory",
        price=6999,
        memory_type="DDR4",
    ),
    Component(
        id="ram-ddr4-16",
        name="Patriot Viper Steel 16 GB DDR4",
        category="memory",
        price=3999,
        memory_type="DDR4",
    ),
    Component(
        id="ram-ddr5-64",
        name="G.Skill Ripjaws S5 64 GB DDR5",
        category="memory",
        price=18999,
        memory_type="DDR5",
    ),
    Component(
        id="ram-ddr4-16-budget",
        name="Patriot Signature 16 GB DDR4",
        category="memory",
        price=2999,
        tier="budget",
        memory_type="DDR4",
    ),
    Component(
        id="ram-ddr4-16-goodram",
        name="Goodram 16 GB DDR4",
        category="memory",
        price=2799,
        tier="budget",
        memory_type="DDR4",
    ),
    Component(
        id="ram-ddr5-16-budget",
        name="TeamGroup Elite 16 GB DDR5",
        category="memory",
        price=5999,
        tier="budget",
        memory_type="DDR5",
    ),
    Component(
        id="gpu-4070-super",
        name="NVIDIA GeForce RTX 4070 SUPER",
        category="gpu",
        price=69999,
        tdp=220,
        length_mm=300,
    ),
    Component(
        id="gpu-rx-7800-xt",
        name="AMD Radeon RX 7800 XT",
        category="gpu",
        price=57999,
        tdp=263,
        length_mm=332,
    ),
    Component(
        id="gpu-4060",
        name="NVIDIA GeForce RTX 4060",
        category="gpu",
        price=34999,
        tdp=115,
        length_mm=242,
    ),
    Component(
        id="gpu-4070-ti-super",
        name="NVIDIA GeForce RTX 4070 Ti SUPER",
        category="gpu",
        price=89999,
        tdp=285,
        length_mm=305,
    ),
    Component(
        id="gpu-rx-7600",
        name="AMD Radeon RX 7600",
        category="gpu",
        price=29999,
        tdp=165,
        length_mm=204,
    ),
    Component(
        id="gpu-gtx-1650",
        name="NVIDIA GeForce GTX 1650",
        category="gpu",
        price=15999,
        tier="budget",
        tdp=75,
        length_mm=170,
    ),
    Component(
        id="gpu-rx-6400",
        name="AMD Radeon RX 6400",
        category="gpu",
        price=13999,
        tier="budget",
        tdp=53,
        length_mm=165,
    ),
    Component(
        id="gpu-arc-a380",
        name="Intel Arc A380",
        category="gpu",
        price=12999,
        tier="budget",
        tdp=75,
        length_mm=222,
    ),
    Component(
        id="gpu-gtx-1660-super",
        name="NVIDIA GeForce GTX 1660 SUPER",
        category="gpu",
        price=19999,
        tier="budget",
        tdp=125,
        length_mm=229,
    ),
    Component(
        id="psu-rm750e",
        name="Corsair RM750e",
        category="psu",
        price=11999,
        wattage=750,
    ),
    Component(
        id="psu-system-power-650",
        name="System Power 10 650W",
        category="psu",
        price=8999,
        wattage=650,
    ),
    Component(
        id="psu-core-gm-550",
        name="Seasonic CORE GM 550W",
        category="psu",
        price=7499,
        wattage=550,
    ),
    Component(
        id="psu-focus-gx-850",
        name="Seasonic FOCUS GX 850W",
        category="psu",
        price=14999,
        wattage=850,
    ),
    Component(
        id="psu-pf450",
        name="DeepCool PF450 450W",
        category="psu",
        price=3999,
        tier="budget",
        wattage=450,
    ),
    Component(
        id="psu-proton-500",
        name="Chieftec Proton 500W",
        category="psu",
        price=4999,
        tier="budget",
        wattage=500,
    ),
    Component(
        id="psu-atlas-650",
        name="Cougar Atlas 650W",
        category="psu",
        price=6999,
        tier="budget",
        wattage=650,
    ),
    Component(
        id="cooler-ak400",
        name="DeepCool AK400",
        category="cooler",
        price=2999,
        supported_sockets=["LGA1700", "LGA1200", "AM4", "AM5"],
        height_mm=155,
        tdp=220,
    ),
    Component(
        id="cooler-ag400-budget",
        name="DeepCool AG400",
        category="cooler",
        price=2199,
        tier="budget",
        supported_sockets=["LGA1700", "LGA1200", "AM4", "AM5"],
        height_mm=150,
        tdp=220,
    ),
    Component(
        id="cooler-boxed-intel",
        name="Intel Laminar RM1",
        category="cooler",
        price=999,
        tier="budget",
        supported_sockets=["LGA1700"],
        height_mm=47,
        tdp=117,
    ),
    Component(
        id="cooler-boxed-amd",
        name="AMD Wraith Stealth",
        category="cooler",
        price=1299,
        tier="budget",
        supported_sockets=["AM4", "AM5"],
        height_mm=54,
        tdp=95,
    ),
    Component(
        id="cooler-pa120",
        name="Thermalright Peerless Assassin 120 SE",
        category="cooler",
        price=4499,
        supported_sockets=["LGA1700", "LGA1200", "AM4", "AM5"],
        height_mm=157,
        tdp=260,
    ),
    Component(
        id="cooler-ls520",
        name="DeepCool LS520 SE",
        category="cooler",
        price=6999,
        supported_sockets=["LGA1700", "LGA1200", "AM4", "AM5"],
        height_mm=0,
        tdp=280,
    ),
    Component(
        id="storage-nv2-1tb",
        name="Kingston NV2 1 TB",
        category="storage",
        price=6499,
        storage_kind="M.2",
    ),
    Component(
        id="storage-wd-blue-1tb",
        name="WD Blue SN580 1 TB",
        category="storage",
        price=7999,
        storage_kind="M.2",
    ),
    Component(
        id="storage-980-1tb",
        name="Samsung 980 1 TB",
        category="storage",
        price=8999,
        storage_kind="M.2",
    ),
    Component(
        id="storage-sata-480",
        name="Kingston A400 480 GB",
        category="storage",
        price=3499,
        tier="budget",
        storage_kind="2.5 SATA",
    ),
    Component(
        id="storage-sata-1tb",
        name="Samsung 870 EVO 1 TB",
        category="storage",
        price=9999,
        storage_kind="2.5 SATA",
    ),
    Component(
        id="storage-sata-240",
        name="Netac N600S 240 GB",
        category="storage",
        price=1999,
        tier="budget",
        storage_kind="2.5 SATA",
    ),
    Component(
        id="hdd-wd-blue-1tb",
        name="WD Blue 1 TB 7200 RPM",
        category="hdd",
        price=4999,
        drive_bays_35=1,
    ),
    Component(
        id="hdd-seagate-2tb",
        name="Seagate BarraCuda 2 TB",
        category="hdd",
        price=6499,
        drive_bays_35=1,
    ),
    Component(
        id="hdd-toshiba-1tb",
        name="Toshiba P300 1 TB",
        category="hdd",
        price=5199,
        drive_bays_35=1,
    ),
    Component(
        id="hdd-wd-purple-2tb",
        name="WD Purple 2 TB",
        category="hdd",
        price=7299,
        drive_bays_35=1,
    ),
    Component(
        id="hdd-seagate-1tb-budget",
        name="Seagate SkyHawk 1 TB",
        category="hdd",
        price=4299,
        tier="budget",
        drive_bays_35=1,
    ),
    Component(
        id="case-deepcool-matrexx",
        name="DeepCool MATREXX 40 3FS",
        category="case",
        price=4999,
        tier="budget",
        max_gpu_length_mm=320,
        max_cooler_height_mm=165,
        supported_form_factors=["Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-zalman-i3",
        name="Zalman i3 NEO",
        category="case",
        price=5999,
        max_gpu_length_mm=355,
        max_cooler_height_mm=160,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-fractal-pop-air",
        name="Fractal Design Pop Air",
        category="case",
        price=8999,
        max_gpu_length_mm=405,
        max_cooler_height_mm=170,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=3,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-aerocool-cylon",
        name="AeroCool Cylon Mini",
        category="case",
        price=3999,
        tier="budget",
        max_gpu_length_mm=300,
        max_cooler_height_mm=147,
        supported_form_factors=["Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=1,
        drive_bays_25=2,
    ),
    Component(
        id="case-thermaltake-h200",
        name="Thermaltake H200 TG RGB",
        category="case",
        price=7499,
        max_gpu_length_mm=320,
        max_cooler_height_mm=180,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
]


CPU_RELEASE_YEARS = {
    "cpu-i5-14600k": 2023,
    "cpu-i5-12400f": 2022,
    "cpu-i7-14700k": 2023,
    "cpu-r7-7800x3d": 2023,
    "cpu-r5-7600": 2022,
    "cpu-r7-5800x": 2020,
    "cpu-i3-12100f": 2022,
    "cpu-i3-10100f": 2020,
    "cpu-r5-5500": 2022,
    "cpu-r5-4500": 2022,
    "cpu-r5-9600x": 2024,
    "cpu-r7-9700x": 2024,
    "cpu-r7-9800x3d": 2024,
    "cpu-r9-9900x": 2024,
    "cpu-cu7-265k": 2024,
    "amd-ryzen-9-9950x3d2-dual-edition": 2026,
    "amd-ryzen-9-9950x3d": 2025,
    "amd-ryzen-9-9950x": 2024,
    "amd-ryzen-9-9900x3d": 2025,
    "amd-ryzen-7-9850x3d": 2026,
    "cpu-intel-core-ultra-9-285k": 2024,
    "cpu-intel-core-ultra-7-265kf": 2024,
    "cpu-intel-core-ultra-5-245kf": 2024,
    "cpu-intel-core-ultra-5-225f": 2025,
    "cpu-intel-core-ultra-5-225": 2025,
    "cpu-intel-core-i7-14700k": 2023,
    "cpu-intel-core-i7-14700kf": 2023,
    "cpu-intel-core-i9-14900k": 2023,
    "cpu-intel-core-i9-14900kf": 2023,
    "amd-ryzen-9-7950x3d": 2023,
    "amd-ryzen-9-7950x": 2022,
    "amd-ryzen-9-7900x": 2022,
    "amd-ryzen-9-7900": 2023,
    "amd-ryzen-7-7800x3d": 2023,
    "amd-ryzen-7-7700x": 2022,
    "amd-ryzen-5-7600x": 2022,
    "amd-ryzen-5-7600": 2022,
    "amd-ryzen-7-8700g": 2024,
    "amd-ryzen-5-8600g": 2024,
}

CPU_CORE_COUNTS = {
    "cpu-i5-14600k": 14,
    "cpu-i5-12400f": 6,
    "cpu-i7-14700k": 20,
    "cpu-r7-7800x3d": 8,
    "cpu-r5-7600": 6,
    "cpu-r7-5800x": 8,
    "cpu-i3-12100f": 4,
    "cpu-i3-10100f": 4,
    "cpu-r5-5500": 6,
    "cpu-r5-4500": 6,
}

SEED_COMPONENTS = [
    item.model_copy(update={"release_year": CPU_RELEASE_YEARS.get(item.id), "cores": CPU_CORE_COUNTS.get(item.id)})
    if item.category == "cpu"
    else item
    for item in SEED_COMPONENTS
]

CATEGORY_LABELS: dict[Category, str] = {
    "cpu": "Процессор",
    "motherboard": "Материнская плата",
    "memory": "Оперативная память",
    "gpu": "Видеокарта",
    "psu": "Блок питания",
    "cooler": "Охлаждение процессора",
    "storage": "SSD-накопитель",
    "hdd": "Жёсткий диск",
    "case": "Корпус",
}


# Дополнительные модели корпуса с характеристиками из карточек производителей.
# Они добавляются отдельной миграцией, чтобы не требовать пересоздания SQLite-базы.
CASE_EXPANSION = [
    Component(
        id="case-corsair-4000d-airflow",
        name="Corsair 4000D Airflow",
        category="case",
        price=8499,
        max_gpu_length_mm=360,
        max_cooler_height_mm=170,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-nzxt-h5-flow",
        name="NZXT H5 Flow",
        category="case",
        price=6999,
        max_gpu_length_mm=365,
        max_cooler_height_mm=165,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=1,
        drive_bays_25=2,
    ),
    Component(
        id="case-fractal-north",
        name="Fractal Design North",
        category="case",
        price=10999,
        max_gpu_length_mm=355,
        max_cooler_height_mm=170,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-lian-li-lancool-216",
        name="Lian Li LANCOOL 216",
        category="case",
        price=11499,
        max_gpu_length_mm=392,
        max_cooler_height_mm=180,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-bequiet-pure-base-500dx",
        name="Pure Base 500DX",
        category="case",
        price=8999,
        max_gpu_length_mm=369,
        max_cooler_height_mm=190,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=5,
    ),
    Component(
        id="case-cooler-master-td500-mesh-v2",
        name="Cooler Master TD500 Mesh V2",
        category="case",
        price=8499,
        max_gpu_length_mm=410,
        max_cooler_height_mm=165,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-montech-air-903-max",
        name="Montech AIR 903 MAX",
        category="case",
        price=7499,
        tier="budget",
        max_gpu_length_mm=400,
        max_cooler_height_mm=180,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-deepcool-ch560",
        name="DeepCool CH560",
        category="case",
        price=8999,
        max_gpu_length_mm=380,
        max_cooler_height_mm=175,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-thermaltake-ceres-300",
        name="Thermaltake Ceres 300 TG ARGB",
        category="case",
        price=8999,
        max_gpu_length_mm=370,
        max_cooler_height_mm=185,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-phanteks-eclipse-g360a",
        name="Phanteks Eclipse G360A",
        category="case",
        price=7999,
        max_gpu_length_mm=400,
        max_cooler_height_mm=162,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-lian-li-o11-dynamic-evo",
        name="Lian Li O11 Dynamic EVO",
        category="case",
        price=15999,
        max_gpu_length_mm=426,
        max_cooler_height_mm=167,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=3,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
    Component(
        id="case-fractal-meshify-2-compact",
        name="Fractal Design Meshify 2 Compact",
        category="case",
        price=10999,
        max_gpu_length_mm=341,
        max_cooler_height_mm=169,
        supported_form_factors=["ATX", "Micro-ATX", "Mini-ITX"],
        m2_slots=2,
        drive_bays_35=2,
        drive_bays_25=2,
    ),
]


def database_path() -> Path:
    return Path(os.environ.get("PC_CATALOG_DB", Path(__file__).resolve().parent.parent / "data" / "local" / "catalog.sqlite3"))


def initialize_database() -> None:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path, timeout=30) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS components (id TEXT PRIMARY KEY, category TEXT NOT NULL, data TEXT NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS catalog_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'seeded'").fetchone() is None:
            connection.executemany("INSERT OR IGNORE INTO components VALUES (?, ?, ?)", [(item.id, item.category, item.model_dump_json()) for item in SEED_COMPONENTS])
            connection.execute("INSERT INTO catalog_metadata VALUES ('seeded', '1')")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'techfuel_2026'").fetchone() is None:
            data = json.loads((Path(__file__).parent / 'parts_dataset.json').read_text(encoding='utf-8'))
            prices = {'cpu': 25000, 'gpu': 50000, 'motherboard': 18000, 'ram': 8000, 'storage': 7000, 'psu': 9000, 'case': 8000}
            for kind, price in prices.items():
                for row in data[kind]:
                    category = {'ram': 'memory'}.get(kind, kind)
                    factors = {'mATX': 'Micro-ATX', 'ITX': 'Mini-ITX'}
                    component = Component(
                        id='techfuel-' + row['id'], name=row['vendor'] + ' ' + row['model'],
                        category=category, price=price, socket=row.get('socket'),
                        memory_type=row.get('ram_type'), wattage=row.get('wattage_w'),
                        tdp=row.get('tdp_w', row.get('tgp_w')), length_mm=row.get('length_mm'),
                        form_factor=factors.get(row.get('form_factor'), row.get('form_factor')),
                        max_gpu_length_mm=row.get('max_gpu_length_mm'),
                        max_cooler_height_mm=row.get('max_cpu_cooler_mm'),
                        supported_form_factors=[factors.get(x, x) for x in row.get('supports_form_factors', [])],
                        storage_kind='M.2' if str(row.get('form_factor', '')).startswith('M.2') else None,
                        release_year=CPU_RELEASE_YEARS.get(row['id']) if category == 'cpu' else None,
                        cores=row.get('cores') if category == 'cpu' else None,
                        specifications={
                            key: value
                            for key, value in row.items()
                            if key not in {'id', 'vendor', 'model', 'source', 'last_verified', 'notes', 'use_cases'}
                        },
                    )
                    connection.execute('INSERT OR IGNORE INTO components VALUES (?, ?, ?)', (component.id, component.category, component.model_dump_json()))
            connection.execute("INSERT INTO catalog_metadata VALUES ('techfuel_2026', '1')")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'case_expansion_2026'").fetchone() is None:
            connection.executemany(
                "INSERT OR IGNORE INTO components VALUES (?, ?, ?)",
                [(item.id, item.category, item.model_dump_json()) for item in CASE_EXPANSION],
            )
            connection.execute("INSERT INTO catalog_metadata VALUES ('case_expansion_2026', '1')")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'component_specs_2026'").fetchone() is None:
            data = json.loads((Path(__file__).parent / 'parts_dataset.json').read_text(encoding='utf-8'))
            for rows in data.values():
                if not isinstance(rows, list):
                    continue
                for row in rows:
                    if not isinstance(row, dict) or 'id' not in row or 'vendor' not in row or 'model' not in row:
                        continue
                    component_id = 'techfuel-' + row['id']
                    existing = connection.execute("SELECT data FROM components WHERE id = ?", (component_id,)).fetchone()
                    if existing is None:
                        continue
                    component = Component.model_validate_json(existing[0])
                    specifications = {
                        key: value
                        for key, value in row.items()
                        if key not in {'id', 'vendor', 'model', 'source', 'last_verified', 'notes', 'use_cases'}
                    }
                    is_cpu = row.get('id', '').startswith('cpu-') or row.get('id', '').startswith('amd-')
                    release_year = CPU_RELEASE_YEARS.get(row['id']) if is_cpu else None
                    cores = row.get('cores') if is_cpu else None
                    connection.execute(
                        "UPDATE components SET data = ? WHERE id = ?",
                        (component.model_copy(update={'specifications': specifications, 'release_year': release_year, 'cores': cores}).model_dump_json(), component_id),
                    )
            connection.execute("INSERT INTO catalog_metadata VALUES ('component_specs_2026', '1')")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'cpu_metadata_2026'").fetchone() is None:
            for component_id, release_year in CPU_RELEASE_YEARS.items():
                existing = connection.execute("SELECT data FROM components WHERE id = ?", (component_id,)).fetchone()
                if existing is None:
                    continue
                component = Component.model_validate_json(existing[0])
                connection.execute(
                    "UPDATE components SET data = ? WHERE id = ?",
                    (
                        component.model_copy(
                            update={"release_year": release_year, "cores": CPU_CORE_COUNTS.get(component_id, component.cores)}
                        ).model_dump_json(),
                        component_id,
                    ),
                )
            connection.execute("INSERT INTO catalog_metadata VALUES ('cpu_metadata_2026', '1')")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'demo_variants_2026'").fetchone() is None:
            # Explicitly fictional variants preserve the compatibility fields of their source.
            for category in CATEGORY_LABELS:
                rows = connection.execute("SELECT data FROM components WHERE category = ? ORDER BY rowid", (category,)).fetchall()
                sources = [Component.model_validate_json(row[0]) for row in rows]
                if not sources:
                    continue
                for index in range(100):
                    source = sources[index % len(sources)]
                    variant = source.model_copy(update={
                        "id": f"demo-{category}-{index + 1:03d}",
                        "name": f"Демо-вариант {index + 1:03d} ({source.name})",
                        "image": None,
                    })
                    connection.execute("INSERT OR IGNORE INTO components VALUES (?, ?, ?)",
                                       (variant.id, variant.category, variant.model_dump_json()))
            connection.execute("INSERT INTO catalog_metadata VALUES ('demo_variants_2026', '1')")
        if connection.execute("SELECT 1 FROM catalog_metadata WHERE key = 'real_parts_2026'").fetchone() is None:
            data = json.loads((Path(__file__).parent / "real_parts.json").read_text(encoding="utf-8"))
            seen = set()
            for (raw,) in connection.execute("SELECT data FROM components WHERE id NOT LIKE 'demo-%' AND id NOT LIKE 'training-%'"):
                existing = clean_name(Component.model_validate_json(raw))
                seen.add((existing.category, existing.name.casefold()))
            for rows in data.values():
                for row in rows:
                    component = Component.model_validate(row)
                    key = (component.category, clean_name(component).name.casefold())
                    if key in seen:
                        continue
                    connection.execute("INSERT OR IGNORE INTO components VALUES (?, ?, ?)", (component.id, component.category, component.model_dump_json()))
                    seen.add(key)
            connection.execute("INSERT INTO catalog_metadata VALUES ('real_parts_2026', '1')")


def get_component(component_id: str) -> Component | None:
    initialize_database()
    with sqlite3.connect(database_path()) as connection:
        row = connection.execute("SELECT data FROM components WHERE id = ?", (component_id,)).fetchone()
    return clean_name(Component.model_validate_json(row[0])) if row else None


CPU_SPECS = json.loads((Path(__file__).parent / "cpu_specs.json").read_text(encoding="utf-8"))


def clean_name(component: Component) -> Component:
    name = component.name.replace("be quiet!", "").strip()
    if component.id.startswith("demo-"):
        match = re.match(r"^Демо-вариант\s+\d+\s+\((.*)\)$", name, re.IGNORECASE)
        if match:
            name = match.group(1)
    name = re.sub(r"\s*\([^)]*\)", "", name).strip()
    updates = {"name": name}
    if component.category == "cpu":
        specs = component.specifications
        updates.update({"threads": specs.get("threads"), "boost": specs.get("boost_ghz"),
                        "supported_chipsets": specs.get("supported_chipsets"),
                        "performance_tier": specs.get("performance_tier")})
        updates.update(CPU_SPECS.get(name, {}))
    return component.model_copy(update=updates)


def catalog_by_category() -> dict[Category, list[Component]]:
    initialize_database()
    with sqlite3.connect(database_path()) as connection:
        rows = connection.execute("SELECT data FROM components ORDER BY rowid").fetchall()
    result = {category: [] for category in CATEGORY_LABELS}
    seen: set[tuple[str, str]] = set()
    for row in rows:
        component = clean_name(Component.model_validate_json(row[0]))
        if component.id.startswith(("demo-", "training-")):
            continue
        key = (component.category, component.name.casefold())
        if key in seen:
            continue
        seen.add(key)
        result[component.category].append(component)
    return result
