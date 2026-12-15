# Каталог корпусов

Каталог хранится в SQLite и заполняется миграциями при первом обращении к API. Для расширения корпусов используется миграция `case_expansion_2026`, поэтому уже созданную локальную базу не нужно удалять.

В расширение входят 12 моделей Corsair, NZXT, Fractal Design, Lian Li, be quiet!, Cooler Master, Montech, DeepCool, Thermaltake и Phanteks. Для каждой позиции заданы цена для интерфейса, поддерживаемые форм-факторы, максимальная длина видеокарты, максимальная высота кулера и базовые места для накопителей.

Габариты сверены по карточкам производителей:

- [Corsair 4000D Airflow](https://www.corsair.com/us/en/p/pc-cases/cc-9011200-ww/4000d-airflow-tempered-glass-mid-tower-atx-case-black-cc-9011200-ww)
- [NZXT H5 Flow](https://nzxt.com/product/h5-flow)
- [Fractal Design North](https://www.fractal-design.com/products/cases/north/north/charcoal-black/)
- [Lian Li LANCOOL 216](https://lian-li.com/product/lancool-216/)
- [be quiet! Pure Base 500DX](https://www.bequiet.com/en/case/1854)
- [Cooler Master TD500 Mesh V2](https://www.coolermaster.com/catalog/cases/mid-tower/td500-mesh-v2/)
- [Montech AIR 903 MAX](https://www.montechpc.com/air-903-max)
- [DeepCool CH560](https://www.deepcool.com/products/Cases/CH560-Digital-Mid-Tower-Case/2023/16803.shtml)
- [Thermaltake Ceres 300 TG ARGB](https://www.thermaltake.com/ceres-300-tg-argb-mid-tower-chassis.html)
- [Phanteks Eclipse G360A](https://phanteks.com/product/eclipse-g360a/)
- [Lian Li O11 Dynamic EVO](https://lian-li.com/product/o11-dynamic-evo/)
- [Fractal Design Meshify 2 Compact](https://www.fractal-design.com/products/cases/meshify/meshify-2-compact/)

## Демонстрационные варианты

Миграция `demo_variants_2026` добавляет по 100 синтетических вариантов в каждую категорию, копируя характеристики и цену исходных записей. Это не реальные товары или подтверждённые цены. Идентификаторы таких записей начинаются с `demo-`; в отображаемом названии служебный префикс скрыт. Миграция выполняется один раз и не удаляет существующие компоненты.

Учебные модели `training-*` больше не создаются и не отображаются в каталоге; старые записи сохранены для истории сборок. Миграция `real_parts_2026` добавляет модели из [PC Part Dataset](https://github.com/docyx/pc-part-dataset/tree/c52a04ca9465c83997ed335f7767b09a2005dd26), опубликованного под [лицензией MIT](pc-part-dataset-license.txt). Набор датирован июлем 2025 года и получен из PCPartPicker; поля источника сопоставлены с полями проекта скриптом `scripts/import_real_parts.py`. Неизвестные характеристики не заполняются догадками, цены — только условные оценки по категориям, не конвертация цен из источника. Автоматическая проверка не доказывает совместимость компонентов с отсутствующими характеристиками.

Импорт `real_parts_2026` отключён: ранее импортированные позиции скрыты из каталога и сохранены в базе для истории сборок.
