"""Клиент для PokeAPI (https://pokeapi.co/docs/v2)"""
import allure
import requests

from api.base_client import BaseClient


class PokeApiClient(BaseClient):
    @allure.step("Получить покемона {name_or_id}")
    def get_pokemon(self, name_or_id: str | int) -> requests.Response:
        return self.get(f"/pokemon/{name_or_id}")

    # Добавили None для возможности отправки метода без параметров
    @allure.step("Получить список покемонов (limit={limit}, offset={offset})")
    def get_pokemon_list(self, limit: int | None = None, offset: int | None = None) -> requests.Response:
        return self.get("/pokemon/", params={"limit": limit, "offset": offset})

    @allure.step("Получить тип {name_or_id}")
    def get_type(self, name_or_id: str | int) -> requests.Response:
        return self.get(f"/type/{name_or_id}")

    @allure.step("Получить способность {name_or_id}")
    def get_ability(self, name_or_id: str | int) -> requests.Response:
        return self.get(f"/ability/{name_or_id}")

