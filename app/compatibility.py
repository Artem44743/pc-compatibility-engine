from dataclasses import dataclass
import re

from .catalog import CATEGORY_LABELS, Component

REQUIRED_CATEGORIES = ("cpu", "motherboard", "memory", "gpu", "psu")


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
    cooler = selected.get("cooler")
    storage = selected.get("storage")
    hdd = selected.get("hdd")
    case = selected.get("case")

    if cpu and motherboard and cpu.socket and motherboard.socket and cpu.socket != motherboard.socket:
        issues.append(
            f"Сокет не совпадает: {cpu.name} использует {cpu.socket}, "
            f"а плата рассчитана на {motherboard.socket}."
        )

    memories = [item for item in selected.values() if item.category == "memory"]
    if motherboard:
        slots = motherboard.specifications.get("ram_slots")
        def module_count(item):
            kit = str(item.specifications.get("kit") or "")
            match = re.match(r"\s*(\d+)\s*[xх×]", kit, re.IGNORECASE)
            return int(match.group(1)) if match else 1
        used = sum(module_count(item) for item in memories)
        if isinstance(slots, int) and slots > 0 and used > slots:
            issues.append(f"Недостаточно слотов ОЗУ: требуется {used}, на материнской плате {slots}.")
        for item in memories:
            if motherboard.memory_type and item.memory_type and motherboard.memory_type != item.memory_type:
                issues.append(f"Тип памяти не совпадает: плата поддерживает {motherboard.memory_type}, а выбран модуль {item.memory_type}.")

    if cooler and cpu and cpu.socket and cooler.supported_sockets and cpu.socket not in cooler.supported_sockets:
        issues.append(
            f"Кулер не поддерживает сокет процессора: выбран {cooler.name}, "
            f"а процессор использует {cpu.socket}."
        )

    if cooler and cpu and cooler.tdp and cpu.tdp and cooler.tdp < cpu.tdp:
        issues.append(
            f"Недостаточная эффективность охлаждения: кулер рассчитан примерно на {cooler.tdp} Вт, "
            f"а процессор имеет TDP {cpu.tdp} Вт."
        )

    if case and motherboard and motherboard.form_factor and case.supported_form_factors and motherboard.form_factor not in case.supported_form_factors:
        issues.append(
            f"Корпус не поддерживает форм-фактор платы: {case.name} рассчитан на "
            f"{', '.join(case.supported_form_factors)}."
        )

    if case and gpu and case.max_gpu_length_mm and gpu.length_mm and gpu.length_mm > case.max_gpu_length_mm:
        issues.append(
            f"Видеокарта не помещается в корпус: длина {gpu.length_mm} мм, "
            f"допустимо не более {case.max_gpu_length_mm} мм."
        )

    if case and cooler and cooler.height_mm and case.max_cooler_height_mm and cooler.height_mm > case.max_cooler_height_mm:
        issues.append(
            f"Кулер не помещается в корпус: высота {cooler.height_mm} мм, "
            f"допустимо не более {case.max_cooler_height_mm} мм."
        )

    if case and storage:
        if storage.storage_kind == "M.2" and case.m2_slots == 0:
            issues.append(f"В корпусе {case.name} не предусмотрены места для M.2-накопителей.")
        if storage.storage_kind == "2.5 SATA" and case.drive_bays_25 is not None and case.drive_bays_25 < 1:
            issues.append(f"В корпусе {case.name} нет свободного отсека для 2.5-дюймового SSD.")

    if case and hdd and case.drive_bays_35 is not None and case.drive_bays_35 < 1:
        issues.append(f"В корпусе {case.name} нет свободного 3.5-дюймового отсека для HDD.")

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
