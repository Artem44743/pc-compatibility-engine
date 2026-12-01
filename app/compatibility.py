from dataclasses import dataclass

from .catalog import CATEGORY_LABELS, Component

REQUIRED_CATEGORIES = tuple(CATEGORY_LABELS)


@dataclass(frozen=True)
class CheckResult:
    compatible: bool
    status: str
    title: str
    summary: str
    issues: list[str]
    total_price: int
    estimated_power: int


def check_compatibility(selected: dict[str, Component]) -> CheckResult:
    missing = [CATEGORY_LABELS[key] for key in REQUIRED_CATEGORIES if key not in selected]
    issues: list[str] = []

    if missing:
        issues.append(f"Выберите: {', '.join(missing)}.")

    cpu = selected.get("cpu")
    motherboard = selected.get("motherboard")
    memory = selected.get("memory")
    gpu = selected.get("gpu")
    psu = selected.get("psu")

    if cpu and motherboard and cpu.socket != motherboard.socket:
        issues.append(
            f"Сокет не совпадает: {cpu.name} использует {cpu.socket}, "
            f"а плата рассчитана на {motherboard.socket}."
        )

    if motherboard and memory and motherboard.memory_type != memory.memory_type:
        issues.append(
            f"Тип памяти не совпадает: плата поддерживает {motherboard.memory_type}, "
            f"а выбран модуль {memory.memory_type}."
        )

    estimated_power = sum(item.tdp or 0 for item in (cpu, gpu) if item) + 150
    recommended_power = round(estimated_power * 1.2)
    if psu and psu.wattage and psu.wattage < recommended_power:
        issues.append(
            f"Недостаточная мощность БП: рекомендуется не менее {recommended_power} Вт, "
            f"выбран блок на {psu.wattage} Вт."
        )

    if missing:
        status = "incomplete"
        title = "Комплектация не завершена"
        summary = "Добавьте обязательные компоненты, чтобы получить итоговую проверку."
    elif issues:
        status = "incompatible"
        title = "Есть проблемы совместимости"
        summary = "Проверьте пункты ниже перед покупкой компонентов."
    else:
        status = "compatible"
        title = "Сборка совместима"
        summary = "Базовые проверки пройдены, конфигурация готова к следующему шагу."

    return CheckResult(
        compatible=status == "compatible",
        status=status,
        title=title,
        summary=summary,
        issues=issues,
        total_price=sum(item.price for item in selected.values()),
        estimated_power=estimated_power,
    )
