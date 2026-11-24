"""Modelos de respuesta: el contrato que consumen las Pokédex (web, desktop, Android).

FastAPI los publica en /openapi.json; los clientes pueden generar sus tipos desde ahí.
Todos los nombres visibles (`name`) vienen en el idioma pedido (`lang`), con fallback a inglés
y luego al identificador cuando la fuente no tiene traducción.
"""

from typing import Literal

from pydantic import BaseModel

Lang = Literal["es", "en"]


class Ref(BaseModel):
    """Referencia a una entidad: id estable (de PokéAPI), slug en inglés y nombre localizado."""

    id: int
    identifier: str
    name: str


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int


class Sprites(BaseModel):
    """URLs del repo PokeAPI/sprites. Las formas más recientes pueden no tener imagen aún."""

    default: str
    shiny: str
    official_artwork: str


# --------------------------------------------------------------------------- Pokémon


class PokemonListItem(BaseModel):
    id: int
    identifier: str
    name: str
    species_id: int
    is_default: bool
    types: list[Ref]
    base_total: int
    sprites: Sprites


class Stat(BaseModel):
    identifier: str  # hp, attack, defense, special-attack, special-defense, speed
    base_stat: int
    effort: int


class PokemonAbility(BaseModel):
    ability: Ref
    is_hidden: bool
    slot: int


class Variety(BaseModel):
    id: int
    identifier: str
    is_default: bool


class EvolutionNode(BaseModel):
    species_id: int
    identifier: str
    name: str
    evolves_from_species_id: int | None
    default_pokemon_id: int


class Matchup(BaseModel):
    type: Ref
    multiplier: float  # 0, 0.25, 0.5, 1, 2, 4


class PokemonDetail(BaseModel):
    id: int
    identifier: str
    name: str
    genus: str | None
    species_id: int
    is_default: bool
    generation: int
    height_m: float
    weight_kg: float
    base_experience: int | None
    capture_rate: int
    female_ratio: float | None  # None = sin género
    is_baby: bool
    is_legendary: bool
    is_mythical: bool
    types: list[Ref]
    stats: list[Stat]
    base_total: int
    abilities: list[PokemonAbility]
    varieties: list[Variety]
    evolution_chain: list[EvolutionNode]
    defensive_matchups: list[Matchup]
    sprites: Sprites


class LearnsetMove(BaseModel):
    move: Ref
    type: Ref
    damage_class: str
    power: int | None
    accuracy: int | None
    pp: int | None
    method: str  # level-up, machine, egg, tutor...
    level: int  # 0 si el método no es por nivel


class Learnset(BaseModel):
    pokemon_id: int
    version_group: str
    available_version_groups: list[str]
    moves: list[LearnsetMove]


# --------------------------------------------------------------------------- Movimientos


class MoveListItem(BaseModel):
    id: int
    identifier: str
    name: str
    type: Ref
    damage_class: str
    power: int | None
    accuracy: int | None
    pp: int | None
    priority: int


class MoveDetail(MoveListItem):
    generation: int
    target: str
    effect_chance: int | None
    learned_by_count: int  # Pokémon (variedades) que lo aprenden en algún juego


# --------------------------------------------------------------------------- Tipos y habilidades


class TypeEfficacy(BaseModel):
    """Matriz de efectividades: factor[atacante][defensor] en porcentaje (0/50/100/200)."""

    types: list[Ref]
    factor: dict[str, dict[str, int]]


class TypeMatchups(BaseModel):
    defending_types: list[Ref]
    matchups: list[Matchup]


class AbilityPokemon(BaseModel):
    pokemon: Ref
    is_hidden: bool


class AbilityDetail(BaseModel):
    id: int
    identifier: str
    name: str
    generation: int
    is_main_series: bool
    pokemon: list[AbilityPokemon]


class VersionGroup(BaseModel):
    id: int
    identifier: str
    generation: int
