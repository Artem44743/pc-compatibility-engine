from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .catalog import CATEGORY_LABELS, Component, catalog_by_category, get_component
from .compatibility import CheckResult, check_compatibility

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="PC Compatibility Engine", version="0.1.0")


class SelectionRequest(BaseModel):
    component_ids: list[str] = Field(default_factory=list, max_length=9)


class CheckResponse(BaseModel):
    compatible: bool
    status: str
    title: str
    summary: str
    issues: list[str]
    total_price: int
    estimated_power: int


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
    categories = catalog_by_category()
    return {
        "categories": [
            {"id": key, "name": name, "components": categories[key]}
            for key, name in CATEGORY_LABELS.items()
        ],
        "count": sum(len(items) for items in categories.values()),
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

