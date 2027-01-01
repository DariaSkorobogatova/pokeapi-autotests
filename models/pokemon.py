"""Модели ответов PokeAPI для проверки схемы."""

from pydantic import BaseModel, ConfigDict


class NamedResource(BaseModel):
    """Ссылка на другой ресурс: {"name": "...", "url": "..."}."""

    model_config = ConfigDict(strict=True)

    name: str
    url: str


class PokemonTypeSlot(BaseModel):
    model_config = ConfigDict(strict=True)

    slot: int
    type: NamedResource


class Pokemon(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
    height: int
    weight: int
    types: list[PokemonTypeSlot]


class PokemonList(BaseModel):
    model_config = ConfigDict(strict=True)

    count: int
    next: str | None
    previous: str | None
    results: list[NamedResource]


class TypeName(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str
    language: NamedResource


class TypePokemon(BaseModel):
    model_config = ConfigDict(strict=True)

    slot: int
    pokemon: NamedResource


class Type(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
    names: list[TypeName]
    pokemon: list[TypePokemon]
