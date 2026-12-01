from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def ids_for(*component_ids: str) -> list[str]:
    return list(component_ids)


def test_catalog_contains_mvp_categories() -> None:
    response = client.get("/api/catalog")

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 24
    assert [category["id"] for category in payload["categories"]] == [
        "cpu",
        "motherboard",
        "memory",
        "gpu",
        "psu",
    ]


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


def test_compare_returns_both_results_and_component_deltas() -> None:
    response = client.post(
        "/api/compare",
        json={
            "first": {
                "component_ids": ids_for(
                    "cpu-i5-12400f",
                    "mb-b660m-d4",
                    "ram-ddr4-32",
                    "gpu-4060",
                    "psu-core-gm-550",
                )
            },
            "second": {
                "component_ids": ids_for(
                    "cpu-r7-7800x3d",
                    "mb-b650-tomahawk",
                    "ram-ddr5-32",
                    "gpu-4070-super",
                    "psu-rm750e",
                )
            },
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["first"]["compatible"] is True
    assert payload["second"]["compatible"] is True
    assert len(payload["rows"]) == 5
    assert payload["rows"][0]["category"] == "cpu"
    assert payload["rows"][0]["price_delta"] > 0
