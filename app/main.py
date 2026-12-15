from pathlib import Path
import re
import sqlite3

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .auth import (
    authenticate_user,
    create_user,
    delete_saved_build,
    delete_session,
    list_saved_builds,
    save_build,
    issue_access_token,
    verify_access_token,
)
from .catalog import CATEGORY_LABELS, Component, catalog_by_category, get_component, database_path, initialize_database, clean_name
from .compatibility import CheckResult, check_compatibility

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Конфигуратор ПК", version="0.1.0")


class SelectionRequest(BaseModel):
    component_ids: list[str] = Field(default_factory=list, max_length=24)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=6, max_length=128)


class RegisterRequest(LoginRequest):
    name: str = Field(min_length=2, max_length=50)


class BuildRequest(SelectionRequest):
    name: str = Field(min_length=1, max_length=80)


class AuthUser(BaseModel):
    id: int
    email: str
    name: str
    role: str = "user"
    access_token: str | None = None


class CheckResponse(BaseModel):
    compatible: bool
    status: str
    title: str
    summary: str
    issues: list[str]
    total_price: int
    estimated_power: int


def _request_user(request: Request) -> dict | None:
    authorization = request.headers.get("authorization", "")
    return verify_access_token(authorization[7:] if authorization.startswith("Bearer ") else None)[0]


def _require_user(request: Request) -> dict:
    user = _request_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Требуется авторизация.")
    return user


def _validate_email(email: str) -> str:
    email = email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=422, detail="Введите корректный email.")
    return email


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/components/{component_id}", include_in_schema=False)
def component_page(component_id: str) -> FileResponse:
    if get_component(component_id) is None:
        raise HTTPException(status_code=404, detail="Компонент не найден.")
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/categories/{category_id}", include_in_schema=False)
def category_page(category_id: str) -> FileResponse:
    if category_id not in CATEGORY_LABELS:
        raise HTTPException(status_code=404, detail="Категория не найдена.")
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/processors", include_in_schema=False)
def processors_page() -> FileResponse:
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


@app.get("/api/components/{component_id}")
def component_details(component_id: str) -> dict:
    component = get_component(component_id)
    if component is None:
        raise HTTPException(status_code=404, detail="Компонент не найден.")
    categories = catalog_by_category()
    return {
        "component": component,
        "category_name": CATEGORY_LABELS[component.category],
        "components": categories[component.category],
    }


@app.get("/api/processors")
def processors() -> dict:
    return {"components": catalog_by_category()["cpu"]}


@app.post("/api/catalog/filter")
def filtered_catalog(request: SelectionRequest) -> dict:
    selected = resolve_selection(request)
    current_issues = compatibility_issues_without_missing(selected)
    categories = catalog_by_category()
    filtered: dict[str, list[Component]] = {}
    for category_id, components in categories.items():
        context = dict(selected)
        for key in list(context):
            if context[key].category == category_id:
                context.pop(key)
        context_issues = compatibility_issues_without_missing(context)
        filtered[category_id] = [
            component
            for component in components
            if not (
                compatibility_issues_without_missing({**context, category_id: component}) - context_issues
            )
        ]
    return {
        "categories": [
            {"id": key, "name": CATEGORY_LABELS[key], "components": filtered[key]}
            for key in CATEGORY_LABELS
        ],
        "count": sum(len(items) for items in filtered.values()),
        "selected_issues": sorted(current_issues),
    }


@app.get("/api/auth/me")
def auth_me(request: Request) -> dict:
    return {"user": _request_user(request)}


@app.post("/api/auth/register", response_model=AuthUser)
def register(payload: RegisterRequest, response: Response) -> AuthUser:
    email = _validate_email(payload.email)
    try:
        user = create_user(email, payload.name, payload.password)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return AuthUser(**user, access_token=issue_access_token(user["id"]))


@app.post("/api/auth/login", response_model=AuthUser)
def login(payload: LoginRequest, response: Response) -> AuthUser:
    email = _validate_email(payload.email)
    user = authenticate_user(email, payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Неверный email или пароль.")
    token = issue_access_token(user["id"])
    current, _ = verify_access_token(token)
    return AuthUser(**current, access_token=token)


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict[str, bool]:
    authorization = request.headers.get("authorization", "")
    _, session = verify_access_token(authorization[7:] if authorization.startswith("Bearer ") else None)
    delete_session(session)
    return {"ok": True}


def _require_admin(request: Request) -> dict:
    user = _require_user(request)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Требуются права администратора.")
    return user


@app.put("/api/admin/components/{component_id}")
def admin_upsert_component(component_id: str, component: Component, request: Request) -> dict:
    _require_admin(request)
    if component_id != component.id or not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", component_id) or component.price < 0 or not component.name.strip():
        raise HTTPException(status_code=422, detail="Проверьте ID, название и цену.")
    normalized_name = clean_name(component).name.casefold()
    if any(item.id != component_id and item.name.casefold() == normalized_name for item in catalog_by_category()[component.category]):
        raise HTTPException(status_code=409, detail="Компонент с таким названием уже есть в категории.")
    initialize_database()
    with sqlite3.connect(database_path()) as connection:
        connection.execute("INSERT INTO components (id, category, data) VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET category=excluded.category, data=excluded.data", (component.id, component.category, component.model_dump_json()))
    return {"ok": True}


@app.delete("/api/admin/components/{component_id}")
def admin_delete_component(component_id: str, request: Request) -> dict:
    _require_admin(request)
    initialize_database()
    with sqlite3.connect(database_path()) as connection:
        result = connection.execute("DELETE FROM components WHERE id = ?", (component_id,))
        if not result.rowcount:
            raise HTTPException(status_code=404, detail="Компонент не найден.")
    return {"ok": True}


@app.get("/api/saved-builds")
def saved_builds(request: Request) -> list[dict]:
    user = _require_user(request)
    return list_saved_builds(user["id"])


@app.post("/api/saved-builds")
def create_saved_build(payload: BuildRequest, request: Request) -> dict:
    user = _require_user(request)
    if not payload.component_ids:
        raise HTTPException(status_code=400, detail="Выберите хотя бы один компонент.")
    selected = resolve_selection(payload)
    result = check_compatibility(selected)
    components = [
        {"id": item.id, "category": item.category, "name": item.name, "price": item.price}
        for category, item in selected.items()
    ]
    build_id = save_build(user["id"], payload.name.strip(), components)
    return {"id": build_id, "name": payload.name.strip(), "total_price": result.total_price}


@app.delete("/api/saved-builds/{build_id}")
def remove_saved_build(build_id: int, request: Request) -> dict[str, bool]:
    user = _require_user(request)
    if not delete_saved_build(user["id"], build_id):
        raise HTTPException(status_code=404, detail="Сборка не найдена.")
    return {"ok": True}


@app.post("/api/check", response_model=CheckResponse)
def compatibility_check(request: SelectionRequest) -> CheckResponse:
    return CheckResponse(**check_selection(request).__dict__)


def resolve_selection(request: SelectionRequest) -> dict[str, Component]:
    selected: dict[str, Component] = {}
    for component_id in request.component_ids:
        component = get_component(component_id)
        if component is None:
            raise HTTPException(status_code=400, detail=f"Unknown component: {component_id}")
        if component.category == "memory" and component.category in selected:
            selected[f"memory_{sum(item.category == 'memory' for item in selected.values())}"] = component
            continue
        if component.category in selected:
            raise HTTPException(
                status_code=400,
                detail=f"Only one component per category is supported: {component.category}",
            )
        selected[component.category] = component
    return selected


def compatibility_issues_without_missing(selected: dict[str, Component]) -> set[str]:
    return {issue for issue in check_compatibility(selected).issues if not issue.startswith("Выберите:")}


def check_selection(request: SelectionRequest) -> CheckResult:
    selected = resolve_selection(request)
    return check_compatibility(selected)

