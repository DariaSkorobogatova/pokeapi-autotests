from pydantic import BaseModel


def assert_status(response, expected: int) -> None:
    assert response.status_code == expected, (
        f"Ожидали статус {expected}, пришёл {response.status_code}: {response.text[:200]}"
    )


def assert_not_found(response) -> None:
    assert_status(response, 404)
    assert response.json()["message"] == "Not Found"


def assert_matches_schema(response, model: type[BaseModel]) -> None:
    assert_status(response, 200)
    model.model_validate(response.json())


    