from typing import Literal

from pydantic import BaseModel, ConfigDict

Category = Literal["cpu", "motherboard", "memory", "gpu", "psu"]


class Component(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    category: Category
    price: int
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
        id="cpu-r7-7800x3d",
        name="AMD Ryzen 7 7800X3D",
        category="cpu",
        price=42999,
        socket="AM5",
        tdp=120,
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
