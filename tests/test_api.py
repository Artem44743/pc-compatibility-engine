from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def ids_for(*component_ids: str) -> list[str]:
    return list(component_ids)


def test_catalog_contains_mvp_categories() -> None:
    response = client.get("/api/catalog")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] >= 150
    assert payload["count"] == sum(len(category["components"]) for category in payload["categories"])
    assert all(len({c["name"].casefold() for c in category["components"]}) == len(category["components"]) for category in payload["categories"])
    assert all(not c["id"].startswith(("training-", "demo-", "pcparts-")) for category in payload["categories"] for c in category["components"])
    assert [category["id"] for category in payload["categories"]] == [
        "cpu",
        "motherboard",
        "memory",
        "gpu",
        "psu",
        "cooler",
        "storage",
        "hdd",
        "case",
    ]


def test_real_catalog_migration_is_idempotent_and_hides_old_training(tmp_path, monkeypatch) -> None:
    import sqlite3
    from app.catalog import database_path

    monkeypatch.setenv("PC_CATALOG_DB", str(tmp_path / "catalog.sqlite3"))
    first = client.get("/api/catalog").json()
    second = client.get("/api/catalog").json()
    assert first["count"] == second["count"]
    with sqlite3.connect(database_path()) as connection:
        assert connection.execute("SELECT COUNT(*) FROM components WHERE id LIKE 'training-%'").fetchone()[0] == 0
    assert not any(item["id"].startswith("pcparts-") for category in first["categories"] for item in category["components"])


def test_compatible_configuration() -> None:
    response = client.post(
        "/api/check",
        json={
            "component_ids": ids_for(
                "cpu-i5-14600k",
                "mb-b760-plus",
                "ram-ddr5-32",
                "gpu-4070-super",
                "psu-rm750e",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["compatible"] is True
    assert payload["status"] == "compatible"
    assert payload["issues"] == []


def test_multiple_memory_modules_count_and_price() -> None:
    board = client.get("/api/components/mb-a520m").json()["component"]
    assert board["specifications"]["ram_slots"] == 2
    single = client.post("/api/check", json={"component_ids": ["mb-a520m", "ram-ddr4-32"]}).json()
    double = client.post("/api/check", json={"component_ids": ["mb-a520m", "ram-ddr4-32", "ram-ddr4-32"]}).json()
    assert double["total_price"] > single["total_price"]
    assert not any("Недостаточно слотов ОЗУ" in issue for issue in double["issues"])
    triple = client.post("/api/check", json={"component_ids": ["mb-a520m", "ram-ddr4-32", "ram-ddr4-32", "ram-ddr4-32"]}).json()
    assert any("Недостаточно слотов ОЗУ" in issue for issue in triple["issues"])


def test_incompatible_socket_and_memory_are_explained() -> None:
    response = client.post(
        "/api/check",
        json={
            "component_ids": ids_for(
                "cpu-i5-14600k",
                "mb-b650-tomahawk",
                "ram-ddr4-32",
                "gpu-4070-super",
                "psu-rm750e",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["compatible"] is False
    assert payload["status"] == "incompatible"
    assert len(payload["issues"]) == 2
    assert "Сокет" in payload["issues"][0]
    assert "Тип памяти" in payload["issues"][1]


def test_incomplete_configuration_lists_missing_categories() -> None:
    response = client.post("/api/check", json={"component_ids": ["cpu-r7-7800x3d"]})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "incomplete"
    assert "Материнская плата" in payload["issues"][0]


def test_unknown_component_is_rejected() -> None:
    response = client.post("/api/check", json={"component_ids": ["cpu-does-not-exist"]})

    assert response.status_code == 400
    assert "Unknown component" in response.json()["detail"]


def test_catalog_marks_budget_components() -> None:
    response = client.get("/api/catalog")

    budget_components = [
        component
        for category in response.json()["categories"]
        for component in category["components"]
        if component["tier"] == "budget"
    ]

    assert response.status_code == 200
    assert len(budget_components) >= 26
    assert any(component["id"] == "cpu-r5-4500" for component in budget_components)


def test_component_display_names_are_clean() -> None:
    response = client.get("/api/catalog")
    names = [
        component["name"]
        for category in response.json()["categories"]
        for component in category["components"]
    ]

    assert all("be quiet!" not in name for name in names)
    assert all("(" not in name and ")" not in name for name in names)


def test_extended_compatible_configuration() -> None:
    response = client.post(
        "/api/check",
        json={
            "component_ids": ids_for(
                "cpu-r5-7600",
                "mb-b650-tomahawk",
                "ram-ddr5-32",
                "gpu-4060",
                "psu-system-power-650",
                "cooler-ak400",
                "storage-nv2-1tb",
                "hdd-wd-blue-1tb",
                "case-zalman-i3",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["compatible"] is True
    assert payload["issues"] == []


def test_case_rejects_gpu_that_is_too_long() -> None:
    response = client.post(
        "/api/check",
        json={
            "component_ids": ids_for(
                "cpu-r5-7600",
                "mb-b650-tomahawk",
                "ram-ddr5-32",
                "gpu-rx-7800-xt",
                "psu-focus-gx-850",
                "cooler-ak400",
                "case-aerocool-cylon",
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["compatible"] is False
    assert any("Видеокарта не помещается" in issue for issue in payload["issues"])


def test_catalog_includes_expanded_case_selection() -> None:
    response = client.get("/api/catalog")

    assert response.status_code == 200
    case_category = next(category for category in response.json()["categories"] if category["id"] == "case")
    assert len(case_category["components"]) >= 30
    assert any(component["id"] == "case-corsair-4000d-airflow" for component in case_category["components"])


def test_imported_configuration_has_no_generic_missing_spec_warning() -> None:
    response = client.post(
        "/api/check",
        json={
            "component_ids": ids_for(
                "techfuel-cpu-r5-9600x",
                "techfuel-mb-b650-tomahawk",
                "techfuel-ram-ddr5-32gb-6000",
                "techfuel-gpu-rtx-5060-ti-16gb",
                "techfuel-psu-750w-gold",
            )
        },
    )

    assert response.status_code == 200
    assert all("не указаны все характеристики" not in issue for issue in response.json()["issues"])



def test_catalog_persists_changes(tmp_path, monkeypatch) -> None:
    import sqlite3

    database = tmp_path / "catalog.sqlite3"
    monkeypatch.setenv("PC_CATALOG_DB", str(database))
    initial_count = client.get("/api/catalog").json()["count"]
    assert initial_count >= 150
    with sqlite3.connect(database) as connection:
        connection.execute("DELETE FROM components WHERE id = ?", ("cpu-i3-10100f",))
    assert client.get("/api/catalog").json()["count"] == initial_count - 1
    assert client.post("/api/check", json={"component_ids": ["cpu-i3-10100f"]}).status_code == 400


def test_catalog_filter_keeps_only_compatible_motherboards() -> None:
    response = client.post("/api/catalog/filter", json={"component_ids": ["cpu-i5-14600k"]})

    assert response.status_code == 200
    motherboard_category = next(
        category for category in response.json()["categories"] if category["id"] == "motherboard"
    )
    motherboard_ids = {component["id"] for component in motherboard_category["components"]}
    assert "mb-b760-plus" in motherboard_ids
    assert "mb-b650-tomahawk" not in motherboard_ids


def test_component_details_returns_category_list_and_specs() -> None:
    response = client.get("/api/components/cpu-i5-14600k")

    assert response.status_code == 200
    payload = response.json()
    assert payload["component"]["id"] == "cpu-i5-14600k"
    assert payload["category_name"] == "Процессор"
    assert len(payload["components"]) >= 10
    assert payload["component"]["socket"] == "LGA1700"


def test_imported_component_details_include_extended_specifications() -> None:
    response = client.get("/api/components/techfuel-cpu-r5-9600x")

    assert response.status_code == 200
    payload = response.json()["component"]
    assert payload["specifications"]["cores"] == 6
    assert payload["specifications"]["threads"] == 12


def test_unknown_component_details_are_rejected() -> None:
    response = client.get("/api/components/component-does-not-exist")

    assert response.status_code == 404


def test_processors_page_returns_cpu_catalog_with_release_year() -> None:
    response = client.get("/api/processors")

    assert response.status_code == 200
    components = response.json()["components"]
    assert len(components) >= 35
    cpu = next(component for component in components if component["id"] == "cpu-i5-14600k")
    assert cpu["release_year"] == 2023
    assert cpu["socket"] == "LGA1700"


def test_component_page_is_available_for_direct_navigation() -> None:
    response = client.get("/components/cpu-i5-14600k")

    assert response.status_code == 200
    assert "performance-comparison-1" in response.text


def test_user_can_save_and_delete_own_build(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("PC_CATALOG_DB", str(tmp_path / "catalog.sqlite3"))
    with TestClient(app) as auth_client:
        register = auth_client.post(
            "/api/auth/register",
            json={"name": "Иван", "email": "builder@example.com", "password": "strong-password"},
        )
        assert register.status_code == 200
        assert register.json()["email"] == "builder@example.com"
        assert register.json()["name"] == "Иван"
        auth_client.headers["Authorization"] = "Bearer " + register.json()["access_token"]
        assert auth_client.get("/api/auth/me").json()["user"]["email"] == "builder@example.com"
        assert auth_client.get("/api/auth/me").json()["user"]["name"] == "Иван"

        saved = auth_client.post(
            "/api/saved-builds",
            json={
                "name": "Моя Intel-сборка",
                "component_ids": [
                    "cpu-i5-14600k",
                    "mb-b760-plus",
                    "ram-ddr5-32",
                    "gpu-4070-super",
                    "psu-rm750e",
                ],
            },
        )
        assert saved.status_code == 200

        builds = auth_client.get("/api/saved-builds")
        assert builds.status_code == 200
        assert builds.json()[0]["name"] == "Моя Intel-сборка"
        assert len(builds.json()[0]["items"]) == 5
        assert builds.json()[0]["total_price"] > 0

        deleted = auth_client.delete(f"/api/saved-builds/{builds.json()[0]['id']}")
        assert deleted.status_code == 200
        assert auth_client.get("/api/saved-builds").json() == []

        auth_client.post("/api/auth/logout")
        assert auth_client.get("/api/auth/me").json()["user"] is None
        login = auth_client.post(
            "/api/auth/login",
            json={"email": "builder@example.com", "password": "strong-password"},
        )
        assert login.status_code == 200
        assert login.json()["name"] == "Иван"


def test_saved_builds_require_authentication(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("PC_CATALOG_DB", str(tmp_path / "catalog.sqlite3"))

    assert client.get("/api/saved-builds").status_code == 401
    assert client.post(
        "/api/saved-builds",
        json={"name": "Без сессии", "component_ids": ["cpu-i5-14600k"]},
    ).status_code == 401


def test_admin_catalog_access_and_jwt_revocation(tmp_path, monkeypatch) -> None:
    import sqlite3
    monkeypatch.setenv("PC_CATALOG_DB", str(tmp_path / "catalog.sqlite3"))
    with TestClient(app) as admin_client:
        registered = admin_client.post("/api/auth/register", json={"name": "Admin", "email": "admin@example.test", "password": "long-password"}).json()
        headers = {"Authorization": "Bearer " + registered["access_token"]}
        component = {"id": "admin-test-cpu", "name": "Test CPU", "category": "cpu", "price": 100, "socket": "AM5"}
        assert admin_client.put("/api/admin/components/admin-test-cpu", json=component, headers=headers).status_code == 403
        with sqlite3.connect(tmp_path / "catalog.sqlite3") as connection:
            connection.execute("UPDATE users SET role='admin' WHERE id=?", (registered["id"],))
        assert admin_client.put("/api/admin/components/admin-test-cpu", json=component, headers=headers).status_code == 200
        assert admin_client.get("/api/components/admin-test-cpu").status_code == 200
        assert admin_client.delete("/api/admin/components/admin-test-cpu", headers=headers).status_code == 200
        assert admin_client.get("/api/components/admin-test-cpu").status_code == 404
        assert admin_client.post("/api/auth/logout", headers=headers).status_code == 200
        assert admin_client.get("/api/saved-builds", headers=headers).status_code == 401


def test_existing_auth_database_gets_display_name_migration(tmp_path, monkeypatch) -> None:
    import sqlite3

    database = tmp_path / "catalog.sqlite3"
    monkeypatch.setenv("PC_CATALOG_DB", str(database))
    with sqlite3.connect(database) as connection:
        connection.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at INTEGER NOT NULL)"
        )
        connection.execute(
            "INSERT INTO users(email, password_hash, created_at) VALUES (?, ?, ?)",
            ("legacy@example.com", "legacy-hash", 1),
        )
        connection.commit()

    assert client.get("/api/auth/me").json() == {"user": None}
    with sqlite3.connect(database) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        legacy_name = connection.execute("SELECT display_name FROM users").fetchone()[0]
    assert "display_name" in columns
    assert legacy_name == ""


def test_category_pages_cover_catalog_and_reject_unknown():
    categories = client.get("/api/catalog").json()["categories"]
    for category in categories:
        assert client.get(f"/categories/{category['id']}").status_code == 200
    assert client.get("/categories/unknown").status_code == 404


def test_cpu_specs_are_merged_by_name():
    from app.catalog import CPU_SPECS
    cpus = client.get("/api/processors").json()["components"]
    for name, expected in CPU_SPECS.items():
        matches = [cpu for cpu in cpus if cpu["name"] == name]
        assert matches, name
        for cpu in matches:
            for key, value in expected.items():
                assert cpu[key] == value, (name, key)
    assert all(all(key in cpu for key in ("threads", "boost", "supported_chipsets", "performance_tier", "image")) for cpu in cpus)


def test_filter_chain_and_removal():
    def filtered(ids, category):
        response = client.post("/api/catalog/filter", json={"component_ids": ids})
        assert response.status_code == 200
        return next(c["components"] for c in response.json()["categories"] if c["id"] == category)

    boards = filtered(["cpu-r5-7600"], "motherboard")
    assert boards and all(not board["socket"] or board["socket"] == "AM5" for board in boards)
    memory = filtered(["cpu-r5-7600", "mb-x670-p"], "memory")
    assert memory and all(not ram["memory_type"] or ram["memory_type"] == "DDR5" for ram in memory)
    boards_after_removal = filtered([], "motherboard")
    assert any(board["socket"] == "LGA1700" for board in boards_after_removal)
    psus = filtered(["cpu-i7-14700k"], "psu")
    assert all(not psu["wattage"] or psu["wattage"] >= round((253 + 150) * 1.2) for psu in psus)
