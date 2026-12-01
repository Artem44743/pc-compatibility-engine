from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .catalog import CATEGORY_LABELS, COMPONENTS, Component, catalog_by_category, get_component
from .compatibility import CheckResult, check_compatibility

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="PC Compatibility Engine", version="0.1.0")


class SelectionRequest(BaseModel):
    component_ids: list[str] = Field(default_factory=list, max_length=5)


class CheckResponse(BaseModel):
    compatible: bool
    status: str
    title: str
    summary: str
    issues: list[str]
    total_price: int
    estimated_power: int


class CompareRequest(BaseModel):
    first: SelectionRequest
    second: SelectionRequest


class ComparisonRow(BaseModel):
    category: str
    category_name: str
    first_name: str
    second_name: str
    price_delta: int
    power_delta: int


class CompareResponse(BaseModel):
    first: CheckResponse
    second: CheckResponse
    rows: list[ComparisonRow]


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/static/{file_path:path}", include_in_schema=False)
def static_file(file_path: str) -> FileResponse:
    path = (BASE_DIR / "static" / file_path).resolve()
    static_root = (BASE_DIR / "static").resolve()
    if static_root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Static file not found")
    return FileResponse(path)


@app.get("/api/catalog")
def catalog() -> dict:
    return {
        "categories": [
            {"id": key, "name": name, "components": catalog_by_category()[key]}
            for key, name in CATEGORY_LABELS.items()
        ],
        "count": len(COMPONENTS),
    }


@app.post("/api/check", response_model=CheckResponse)
def compatibility_check(request: SelectionRequest) -> CheckResponse:
    return CheckResponse(**check_selection(request).__dict__)


def check_selection(request: SelectionRequest) -> CheckResult:
    selected: dict[str, Component] = {}
    for component_id in request.component_ids:
        component = get_component(component_id)
        if component is None:
            raise HTTPException(status_code=400, detail=f"Unknown component: {component_id}")
        if component.category in selected:
            raise HTTPException(
                status_code=400,
                detail=f"Only one component per category is supported: {component.category}",
            )
        selected[component.category] = component
    return check_compatibility(selected)


@app.post("/api/compare", response_model=CompareResponse)
def compare_builds(request: CompareRequest) -> CompareResponse:
    first_result = CheckResponse(**check_selection(request.first).__dict__)
    second_result = CheckResponse(**check_selection(request.second).__dict__)
    first_components = {get_component(item) for item in request.first.component_ids}
    second_components = {get_component(item) for item in request.second.component_ids}
    first_by_category = {item.category: item for item in first_components if item}
    second_by_category = {item.category: item for item in second_components if item}
    rows = []
    for category, category_name in CATEGORY_LABELS.items():
        first = first_by_category.get(category)
        second = second_by_category.get(category)
        rows.append(
            ComparisonRow(
                category=category,
                category_name=category_name,
                first_name=first.name if first else "Не выбран",
                second_name=second.name if second else "Не выбран",
                price_delta=(second.price if second else 0) - (first.price if first else 0),
                power_delta=(second.tdp or 0 if second else 0) - (first.tdp or 0 if first else 0),
            )
        )
    return CompareResponse(first=first_result, second=second_result, rows=rows)
