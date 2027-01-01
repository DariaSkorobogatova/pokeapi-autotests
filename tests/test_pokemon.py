"""Тесты эндпоинта /pokemon/{name_or_id}."""

from urllib.parse import parse_qs, urlparse

import allure
import pytest

from assertions.response_checks import assert_matches_schema, assert_not_found, assert_status
from config import MAX_RESPONSE_TIME_SECONDS
from models.pokemon import Pokemon, PokemonList, Type


def test_get_pokemon_by_name_returns_200(pokeapi):
    response = pokeapi.get_pokemon("pikachu")

    assert_status(response, 200)


@pytest.mark.smoke
def test_get_pokemon_by_name_returns_correct_name(pokeapi):
    response = pokeapi.get_pokemon("pikachu")

    assert_status(response, 200)
    body = response.json()
    assert body["name"] == "pikachu"
    assert body["id"] == 25


def test_get_pokemon_by_id_returns_correct_name(pokeapi):
    response = pokeapi.get_pokemon("25")

    assert_status(response, 200)
    body = response.json()
    assert body["name"] == "pikachu"
    assert body["id"] == 25


def test_get_pokemon_returns_json_content_type(pokeapi):
    response = pokeapi.get_pokemon("bulbasaur")

    assert_status(response, 200)
    assert response.headers["Content-Type"].startswith("application/json")


@pytest.mark.negative
def test_get_unknown_pokemon_returns_404(pokeapi):
    response = pokeapi.get_pokemon("definitely-not-a-pokemon")

    assert_not_found(response)


@pytest.mark.parametrize(
    "name, expected_id",
    [("ditto", 132), ("eevee", 133), ("vaporeon", 134), ("flareon", 136), ("porygon", 137)],
)
def test_get_pokemons_by_name_returns_correct_ids(pokeapi, name, expected_id):
    response = pokeapi.get_pokemon(name)

    assert_status(response, 200)
    body = response.json()
    assert body["id"] == expected_id


def test_time_to_first_byte_get_pokemon_by_name(pokeapi):
    response = pokeapi.get_pokemon("mew")

    assert_status(response, 200)
    elapsed = response.elapsed.total_seconds()
    assert elapsed < MAX_RESPONSE_TIME_SECONDS, (
        f"Ответ занял {elapsed:.2f} сек., допустимо до {MAX_RESPONSE_TIME_SECONDS} сек."
    )


@pytest.mark.parametrize(
    "name, expected_type", [("pikachu", "electric"), ("bulbasaur", "grass"), ("charmander", "fire")]
)
def test_get_pokemon_type_by_name(pokeapi, name, expected_type):
    response = pokeapi.get_pokemon(name)

    assert_status(response, 200)
    body = response.json()
    # перебираем все типы на случай, если их у покемона несколько
    type_names = [item["type"]["name"] for item in body["types"]]
    assert expected_type in type_names


@pytest.mark.parametrize("wrong_id", [pytest.param(0, marks=pytest.mark.negative), -1, 5000, 99_999])
def test_get_pokemon_by_invalid_id_returns_404(pokeapi, wrong_id):
    response = pokeapi.get_pokemon(wrong_id)
    assert_not_found(response)


@pytest.mark.smoke
def test_get_pokemon_list_returns_requested_number_of_results(pokeapi):
    limit = 5

    response = pokeapi.get_pokemon_list(limit=limit, offset=0)

    assert_status(response, 200)
    body = response.json()
    assert len(body["results"]) == limit


def test_get_pokemon_list_without_params_returns_default_number_of_results(pokeapi):
    expected_default_limit = 20

    response = pokeapi.get_pokemon_list()

    assert_status(response, 200)
    body = response.json()
    assert len(body["results"]) == expected_default_limit


def test_get_pokemon_list_offset_shifts_results(pokeapi):
    shift = 3

    full_response = pokeapi.get_pokemon_list(limit=10, offset=0)
    shifted_response = pokeapi.get_pokemon_list(limit=10, offset=shift)

    with allure.step(f"Проверить, что со сдвигом на {shift} первым идёт элемент с индексом {shift}"):
        assert_status(full_response, 200)
        assert_status(shifted_response, 200)
        full_list = full_response.json()["results"]
        shifted_list = shifted_response.json()["results"]
        assert shifted_list[0] == full_list[shift]


def test_get_pokemon_list_offset_24th_pokemon_is_pikachu(pokeapi):
    shift = 24

    response = pokeapi.get_pokemon_list(limit=1, offset=shift)

    assert_status(response, 200)
    body = response.json()
    assert body["results"][0]["name"] == "pikachu"


def test_get_pokemon_list_first_page_has_no_previous(pokeapi):
    offset = 0

    response = pokeapi.get_pokemon_list(offset=offset)

    assert_status(response, 200)
    assert response.json()["previous"] is None


def test_get_pokemon_list_next_points_to_following_page(pokeapi):
    limit = 5
    offset = 10

    response = pokeapi.get_pokemon_list(limit=limit, offset=offset)

    with allure.step("Проверить параметры offset и limit в ссылке next"):
        assert_status(response, 200)
        next_url: str = response.json()["next"]
        # parse_qs превращает query-параметры в словарь: {"offset": ["15"], "limit": ["5"]}
        next_params = parse_qs(urlparse(next_url).query)
        # значения приходят строками и в списках, поэтому сравниваем со списком из строки
        assert next_params["offset"] == [str(offset + limit)]
        assert next_params["limit"] == [str(limit)]


def test_get_pokemon_list_last_page_has_no_next(pokeapi):
    limit = 5

    with allure.step("Узнать общее количество покемонов"):
        first_response = pokeapi.get_pokemon_list()
        assert_status(first_response, 200)
        total_pokemon = first_response.json()["count"]

    # берем такой offset, чтобы оказаться на последней странице, а не за ее пределами
    with allure.step("Проверить последнюю страницу: есть limit покемонов и нет ссылки next"):
        last_response = pokeapi.get_pokemon_list(limit=limit, offset=total_pokemon - limit)
        assert_status(last_response, 200)
        body = last_response.json()
        assert body["next"] is None
        assert len(body["results"]) == limit


def test_get_pokemon_list_offset_beyond_end_returns_empty_results(pokeapi):
    with allure.step("Узнать общее количество покемонов"):
        first_response = pokeapi.get_pokemon_list()
        assert_status(first_response, 200)
        total_pokemon = first_response.json()["count"]

    # берем такой offset, чтобы оказаться за пределами последней страницы
    with allure.step("Проверить, что за пределами списка нет ссылки next и результатов"):
        response = pokeapi.get_pokemon_list(offset=total_pokemon)
        assert_status(response, 200)
        body = response.json()
        assert body["next"] is None
        assert body["results"] == []


def test_get_pokemon_list_next_page_has_no_previous_page_pokemons(pokeapi):
    limit = 3
    offset = 100

    first_page_response = pokeapi.get_pokemon_list(limit=limit, offset=offset)

    with allure.step("Проверить первую страницу и запомнить имена покемонов"):
        assert_status(first_page_response, 200)
        body = first_page_response.json()
        first_page_names = [pokemon["name"] for pokemon in body["results"]]
        next_url: str = body["next"]

    with allure.step("Перейти по ссылке next на вторую страницу"):
        second_page_response = pokeapi.get_by_url(next_url)
        assert_status(second_page_response, 200)
        body = second_page_response.json()
        second_page_names = [pokemon["name"] for pokemon in body["results"]]
        assert len(second_page_names) == limit

    with allure.step("Проверить, что на страницах нет повторяющихся покемонов"):
        # пересечение множеств, если общих покемонов нет, получаем пустое множество set()
        common = set(first_page_names) & set(second_page_names)
        # пустое множество - это False, а not False - это True, соответственно assert пройдет
        assert not common, f"Покемоны повторяются на обеих страницах: {common}"


@pytest.mark.parametrize(
    "type, expected_name",
    [
        pytest.param("electric", "pikachu", marks=pytest.mark.smoke),
        ("water", "squirtle"),
        ("grass", "bulbasaur"),
        ("fire", "charmander"),
    ],
)
def test_get_type_contains_expected_pokemon(pokeapi, type, expected_name):
    response = pokeapi.get_type(type)

    assert_status(response, 200)
    body = response.json()
    pokemon_names = [entry["pokemon"]["name"] for entry in body["pokemon"]]
    assert expected_name in pokemon_names


@pytest.mark.smoke
def test_get_ability_magician_returns_magician_in_eng_language(pokeapi):
    response = pokeapi.get_ability("magician")

    assert_status(response, 200)
    body = response.json()
    eng_name = [entry["name"] for entry in body["names"] if entry["language"]["name"] == "en"]
    assert len(eng_name) == 1
    assert "Magician" in eng_name


def test_get_pokemon_type_urls_lead_to_matching_types(pokeapi):
    pokemon_name = "bulbasaur"  # два типа: grass и poison

    pokemon_response = pokeapi.get_pokemon(pokemon_name)
    assert_status(pokemon_response, 200)

    for entry in pokemon_response.json()["types"]:
        type_name = entry["type"]["name"]
        with allure.step(f"Проверить тип {type_name} по ссылке из карточки покемона"):
            type_response = pokeapi.get_by_url(entry["type"]["url"])

            assert_status(type_response, 200)
            type_body = type_response.json()
            assert type_body["name"] == type_name
            type_pokemon_names = [p["pokemon"]["name"] for p in type_body["pokemon"]]
            assert pokemon_name in type_pokemon_names, (
                f"{pokemon_name} не найден в списке покемонов типа {type_name}"
            )


@pytest.mark.parametrize("name", ["pikachu", "bulbasaur", "charmander"])
def test_get_pokemon_response_matches_schema(pokeapi, name):
    response = pokeapi.get_pokemon(name)

    assert_matches_schema(response, Pokemon)


@pytest.mark.parametrize("limit, offset", [(5, 0), (3, 100)])
def test_get_pokemon_list_matches_schema(pokeapi, limit, offset):
    response = pokeapi.get_pokemon_list(limit=limit, offset=offset)

    assert_matches_schema(response, PokemonList)


@pytest.mark.parametrize("type_name", ["electric", "water", "grass", "fire"])
def test_get_type_matches_schema(pokeapi, type_name):
    response = pokeapi.get_type(type_name)

    assert_matches_schema(response, Type)
