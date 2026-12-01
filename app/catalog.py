from typing import Literal

from pydantic import BaseModel, ConfigDict

Category = Literal["cpu", "motherboard", "memory", "gpu", "psu"]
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


COMPONENTS = [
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
    ),
    Component(
        id="gpu-rx-7800-xt",
        name="AMD Radeon RX 7800 XT",
        category="gpu",
        price=57999,
        tdp=263,
    ),
    Component(
        id="gpu-4060",
        name="NVIDIA GeForce RTX 4060",
        category="gpu",
        price=34999,
        tdp=115,
    ),
    Component(
        id="gpu-4070-ti-super",
        name="NVIDIA GeForce RTX 4070 Ti SUPER",
        category="gpu",
        price=89999,
        tdp=285,
    ),
    Component(
        id="gpu-rx-7600",
        name="AMD Radeon RX 7600",
        category="gpu",
        price=29999,
        tdp=165,
    ),
    Component(
        id="gpu-gtx-1650",
        name="NVIDIA GeForce GTX 1650",
        category="gpu",
        price=15999,
        tier="budget",
        tdp=75,
    ),
    Component(
        id="gpu-rx-6400",
        name="AMD Radeon RX 6400",
        category="gpu",
        price=13999,
        tier="budget",
        tdp=53,
    ),
    Component(
        id="gpu-arc-a380",
        name="Intel Arc A380",
        category="gpu",
        price=12999,
        tier="budget",
        tdp=75,
    ),
    Component(
        id="gpu-gtx-1660-super",
        name="NVIDIA GeForce GTX 1660 SUPER",
        category="gpu",
        price=19999,
        tier="budget",
        tdp=125,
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
        name="be quiet! System Power 10 650W",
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
]

CATEGORY_LABELS: dict[Category, str] = {
    "cpu": "Процессор",
    "motherboard": "Материнская плата",
    "memory": "Оперативная память",
    "gpu": "Видеокарта",
    "psu": "Блок питания",
}


def get_component(component_id: str) -> Component | None:
    return next((item for item in COMPONENTS if item.id == component_id), None)


def catalog_by_category() -> dict[Category, list[Component]]:
    return {
        category: [item for item in COMPONENTS if item.category == category]
        for category in CATEGORY_LABELS
    }
